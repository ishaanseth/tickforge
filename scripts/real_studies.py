"""Real-data studies on Nasdaq TotalView-ITCH: every number in results/real/studies.json
and every docs/figures/real_*.png comes from this script.

    make data-study                 # downloads and extracts both days (about 7.7 GB)
    python scripts/real_studies.py  # all studies; --only NAME ... for a subset

Day 1 (07/30/2019) is used to fit; day 2 (08/30/2019) is held out. Window 10:00-15:30
unless a study says otherwise.
"""

from __future__ import annotations

import argparse
import itertools
import json
import time
from pathlib import Path
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt

import tickforge as tf
from tickforge import analysis as an
from tickforge import execution as ex
from tickforge import hawkes
from tickforge import microstructure as mstr
from tickforge import queue_reactive as qr
from tickforge import survival as sv
from tickforge._dtypes import OPEN_NS
from tickforge.flow import DIM, FLOW_NAMES

S = 10**9
T0, T1 = OPEN_NS + 30 * 60 * S, OPEN_NS + 360 * 60 * S
SECONDS = (T1 - T0) / S
SYMS = ["AAPL", "MSFT", "INTC", "CSCO"]
# Reference categorical slots 1-4 (lines and bars only; direct labels throughout).
SLOT = ["#257de0", "#f47230", "#00b894", "#f2a600"]
SYM_COLOR = dict(zip(SYMS, SLOT, strict=True))
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
TICK = 0.01

plt.rcParams.update(
    {
        "figure.dpi": 130,
        "savefig.dpi": 130,
        "font.size": 9,
        "axes.edgecolor": INK2,
        "axes.labelcolor": INK,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "text.color": INK,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "lines.linewidth": 2.0,
        "legend.frameon": False,
        "axes.axisbelow": True,
    }
)

Records = npt.NDArray[np.void]


def save(fig: Any, path: Path, source: str) -> None:
    fig.suptitle(source, x=0.01, ha="left", fontsize=8.5, color=INK2)
    fig.tight_layout()
    place_labels()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("wrote", path, flush=True)


_PENDING: dict[int, tuple[Any, list[tuple[float, float, str]]]] = {}


def label_end(ax: Any, x: npt.ArrayLike, y: npt.ArrayLike, text: str, color: str) -> None:
    """Queues a direct label at the last finite point; `place_labels` lays them out."""
    xs, ys = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = np.isfinite(xs) & np.isfinite(ys)
    if ok.any():
        _PENDING.setdefault(id(ax), (ax, []))[1].append((float(xs[ok][-1]), float(ys[ok][-1]), text))


def place_labels(min_gap_px: float = 13.0) -> None:
    """Places queued end labels, nudging them apart vertically so none overlap."""
    for ax, items in _PENDING.values():
        ax.figure.canvas.draw()
        pts = [(ax.transData.transform((x, y)), t) for x, y, t in items]
        pts.sort(key=lambda p: p[0][1])
        ys = [p[0][1] for p in pts]
        for i in range(1, len(ys)):
            ys[i] = max(ys[i], ys[i - 1] + min_gap_px)
        inv = ax.transData.inverted()
        for (xy, t), y in zip(pts, ys, strict=True):
            ax.annotate(
                t,
                xy=tuple(inv.transform(xy)),
                xytext=(xy[0] + 5, y),
                textcoords="figure pixels",
                va="center",
                fontsize=7.5,
                color=INK,
                annotation_clip=False,
            )
    _PENDING.clear()


def bars(ax: Any, groups: list[str], series: dict[str, list[float]], colors: list[str], fmt: str = "{:.2f}") -> None:
    n = len(series)
    w = 0.8 / n
    x = np.arange(len(groups))
    vertical = n >= 3  # three or more labels side by side collide, so stand them up
    for i, ((name, vals), c) in enumerate(zip(series.items(), colors, strict=False)):
        pos = x - 0.4 + w * (i + 0.5)
        ax.bar(pos, vals, width=w * 0.92, color=c, label=name)
        for p, v in zip(pos, vals, strict=True):
            if np.isfinite(v):
                up = v >= 0
                ax.annotate(
                    fmt.format(v),
                    (p, v),
                    xytext=(0, 2 if up else -2) if vertical else (0, 2 if up else -9),
                    textcoords="offset points",
                    ha="center",
                    va=("bottom" if up else "top") if vertical else "baseline",
                    rotation=90 if vertical else 0,
                    fontsize=6.5,
                    color=INK2,
                )
    ax.set_xticks(x, groups)
    ax.grid(axis="x", visible=False)
    vals_all = np.array([v for vs in series.values() for v in vs], dtype=float)
    vals_all = vals_all[np.isfinite(vals_all)]
    if vals_all.size:
        lo, hi = float(min(vals_all.min(), 0.0)), float(max(vals_all.max(), 0.0))
        span = hi - lo or 1.0
        # headroom for value labels and a legend in the empty band
        ax.set_ylim(lo - (0.18 * span if lo < 0 else 0.0), hi + (0.35 * span if hi > 0 else 0.05 * span))


class Day:
    def __init__(self, data: Path, date: str, sym: str) -> None:
        self.date, self.sym = date, sym
        self.events = tf.read_events(data / f"{date}_{sym}.tfev")
        t = time.perf_counter()
        self.stats, self.tape = tf.replay(self.events)
        self.replay_s = time.perf_counter() - t
        self.ms = an.mid_series(self.tape)
        mo = an.market_orders(self.tape)
        sel = (mo.ts >= T0) & (mo.ts < T1)
        self.mo = an.MarketOrders(mo.ts[sel], mo.side[sel], mo.qty[sel], mo.depth[sel], mo.mid_before[sel])

    def grid(self, step_ns: int, levels: int = 10) -> mstr.GridBook:
        return mstr.grid_book(self.events, T0, T1, step_ns, levels)


# ---------------------------------------------------------------------------
def study_audit(days: dict[tuple[str, str], Day]) -> dict[str, Any]:
    keys = [
        "events",
        "adds",
        "executes",
        "hidden_trades",
        "unknown_refs",
        "duplicate_adds",
        "over_executions",
        "over_cancels",
        "exec_not_at_best",
        "exec_not_at_front",
        "regular_executes",
        "crossed_events_regular",
        "non_monotonic_ts",
        "conserved",
    ]
    out: dict[str, Any] = {}
    for (date, sym), d in days.items():
        out.setdefault(sym, {})[date] = {k: d.stats[k] for k in keys} | {
            "replay_events_per_second": len(d.events) / d.replay_s,
            "market_orders_10_to_1530": len(d.mo.ts),
        }
    return out


def study_ofi(g1: dict[str, mstr.GridBook], g2: dict[str, mstr.GridBook], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4), gridspec_kw={"width_ratios": [1.1, 1]})
    kinds = [
        ("level1", "best level only"),
        ("integrated", "integrated (1st PC of 10 levels)"),
        ("all", "10 levels, OLS"),
    ]
    r2: dict[str, list[float]] = {name: [] for _, name in kinds}
    for sym in SYMS:
        m = mstr.fit_ofi_model(g1[sym], 10)
        w = mstr.ofi_impact_by_window(g1[sym], 1800)
        res[sym] = {
            "in_sample_r2": {k: mstr.ofi_r2(m, g1[sym], k) for k, _ in kinds},
            "out_of_sample_r2": {k: mstr.ofi_r2(m, g2[sym], k) for k, _ in kinds},
            "integrated_weights": m.weights.tolist(),
            "cks_windows": [
                {
                    "start_s": (x.start_ns - OPEN_NS) / S,
                    "beta_ticks_per_share": x.beta,
                    "r2": x.r2,
                    "mean_depth": x.mean_depth,
                }
                for x in w
            ],
        }
        for k, name in kinds:
            r2[name].append(res[sym]["out_of_sample_r2"][k])
        x = [(x.start_ns - OPEN_NS) / S / 3600 + 9.5 for x in w]
        y = [x.beta * x.mean_depth for x in w]
        axs[1].plot(x, y, color=SYM_COLOR[sym], marker="o", ms=3, lw=1.6)
        label_end(axs[1], x, y, sym, SYM_COLOR[sym])
    bars(axs[0], SYMS, r2, [SLOT[1], SLOT[2], SLOT[0]])
    axs[0].set_ylim(0, 1.08)
    axs[0].set_ylabel("R^2 of 1 s mid change, held-out day")
    axs[0].set_title("order-flow imbalance explains price moves", loc="left")
    axs[0].legend(loc="upper left", fontsize=7, ncol=1)
    axs[1].set_xlabel("hour of 07/30/2019 (ET)")
    axs[1].set_ylabel("beta x mean L1 depth (ticks)")
    axs[1].set_ylim(0, None)
    axs[1].set_title("Cont-Kukanov-Stoikov: beta ~ 1 / depth", loc="left")
    save(fig, out_png, src)
    return res


def study_microprice(
    g1: dict[str, mstr.GridBook], g2: dict[str, mstr.GridBook], out_png: Path, src: str
) -> dict[str, Any]:
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4))
    rel: dict[str, list[float]] = {"imbalance-weighted mid": [], "micro-price": []}
    for sym in SYMS:
        mp = mstr.fit_microprice(g1[sym], 10, 2)
        sc = mstr.score_next_move(g2[sym], mp, max_rows=6000)
        clock = mstr.score_fair_values(g2[sym], mp, [10, 100, 300])
        res[sym] = {
            "adjustment_ticks_spread1": mp.adj_ticks[0].tolist(),
            "adjustment_ticks_spread2": mp.adj_ticks[1].tolist(),
            "state_visits": mp.counts.tolist(),
            "next_move_mse_ticks2": {
                "mid": sc.mse_mid,
                "weighted_mid": sc.mse_weighted,
                "micro_price": sc.mse_micro,
                "n": sc.n,
            },
            "clock_mse_ticks2": [
                {
                    "horizon_s": c.horizon_rows / 10,
                    "mid": c.mse_mid,
                    "weighted_mid": c.mse_weighted,
                    "micro_price": c.mse_micro,
                }
                for c in clock
            ],
        }
        x = (np.arange(10) + 0.5) / 10
        axs[0].plot(x, mp.adj_ticks[0], color=SYM_COLOR[sym], marker="o", ms=3)
        label_end(axs[0], x, mp.adj_ticks[0], sym, SYM_COLOR[sym])
        rel["imbalance-weighted mid"].append(100 * (sc.mse_weighted / sc.mse_mid - 1))
        rel["micro-price"].append(100 * (sc.mse_micro / sc.mse_mid - 1))
    axs[0].axhline(0, color=INK2, lw=0.8)
    axs[0].set_xlabel("L1 imbalance  Qb / (Qb + Qa)")
    axs[0].set_ylabel("micro-price - mid (ticks)")
    axs[0].set_xlim(0, 1.12)
    axs[0].set_title("fitted on 07/30, one-tick spread", loc="left")
    bars(axs[1], SYMS, rel, [SLOT[1], SLOT[0]], fmt="{:+.1f}")
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_ylabel("MSE vs mid (%), lower is better")
    axs[1].set_title("predicting the mid after its next move, 08/30", loc="left")
    axs[1].legend(fontsize=7, loc="lower left")
    save(fig, out_png, src)
    return res


def study_volatility(d1: dict[str, Day], out_png: Path, src: str) -> dict[str, Any]:
    steps = [0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60, 120, 300, 600]
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4), gridspec_kw={"width_ratios": [1.3, 1]})
    est: dict[str, list[float]] = {"RV 5 min": [], "two-scale RV": [], "realised kernel": []}
    for sym in SYMS:
        d = d1[sym]
        sig = mstr.signature_plot(d.ms, T0, T1, steps)
        ann = np.sqrt(sig / SECONDS * 252 * 6.5 * 3600)
        v = mstr.noise_robust_variance(d.ms, T0, T1)
        res[sym] = {
            "signature_steps_s": steps,
            "annualised_vol_by_step": ann.tolist(),
            "annualised": {
                "rv_tick": v.annualised(v.rv_all, SECONDS),
                "rv_5min": v.annualised(v.rv_5min, SECONDS),
                "tsrv": v.annualised(v.tsrv, SECONDS),
                "realized_kernel": v.annualised(v.realized_kernel, SECONDS),
            },
            "mid_changes": v.n,
            "kernel_bandwidth": v.bandwidth,
        }
        axs[0].plot(steps, ann * 100, color=SYM_COLOR[sym], marker="o", ms=3)
        label_end(axs[0], steps, ann * 100, sym, SYM_COLOR[sym])
        est["RV 5 min"].append(100 * res[sym]["annualised"]["rv_5min"])
        est["two-scale RV"].append(100 * res[sym]["annualised"]["tsrv"])
        est["realised kernel"].append(100 * res[sym]["annualised"]["realized_kernel"])
    axs[0].set_xscale("log")
    axs[0].set_xlim(0.08, 1300)
    axs[0].set_xlabel("sampling interval (s)")
    axs[0].set_ylabel("annualised volatility of mid (%)")
    axs[0].set_title("signature plot, 07/30", loc="left")
    bars(axs[1], SYMS, est, [SLOT[1], SLOT[2], SLOT[0]], fmt="{:.1f}")
    axs[1].set_ylabel("annualised volatility (%)")
    axs[1].set_title("noise-robust estimators", loc="left")
    axs[1].legend(fontsize=7, loc="upper right")
    save(fig, out_png, src)
    return res


def study_propagator(d1: dict[str, Day], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.3))
    lags = np.arange(1, 1001, dtype=float)
    for sym in SYMS:
        mo, c = d1[sym].mo, SYM_COLOR[sym]
        C = mstr.sign_autocorrelation(mo.side, 1000)
        pl = mstr.fit_power_law(lags[9:], C[10:])
        P = mstr.fit_propagator(mo, 300)
        R = mstr.response_function(mo, d1[sym].ms, 300)
        res[sym] = {
            "market_orders": len(mo.ts),
            "sign_acf": {str(k): float(C[k]) for k in (1, 2, 5, 10, 50, 100, 500, 1000)},
            "acf_power_law_exponent": pl.exponent,
            "acf_power_law_amplitude": pl.amplitude,
            "response_ticks": {str(k): float(R[k] / TICK) for k in (1, 5, 10, 50, 100, 300)},
            "propagator_ticks": {str(k): float(P.G[k] / TICK) for k in (1, 5, 10, 50, 100, 300)},
            "response_fit_max_abs_error_ticks": float(np.nanmax(np.abs(P.response_fit[1:] - R[1:])) / TICK),
        }
        # raw C(l) is noise-dominated past ~30 lags; average it over log-spaced bins
        edges = np.unique(np.round(np.logspace(0, 3, 25)).astype(int))
        lb = np.sqrt(edges[:-1] * edges[1:])
        cb = np.array([C[a:b].mean() for a, b in itertools.pairwise(edges)])
        pos = cb > 0
        axs[0].loglog(lb[pos], cb[pos], color=c, lw=1.2, marker="o", ms=3)
        label_end(axs[0], lb[pos], cb[pos], f"{sym} {pl.exponent:.2f}", c)
        x = np.arange(1, 301)
        axs[1].plot(x, R[1:] / TICK, color=c)
        label_end(axs[1], x, R[1:] / TICK, sym, c)
        axs[2].plot(np.arange(0, 301), P.G / TICK, color=c)
        label_end(axs[2], np.arange(0, 301), P.G / TICK, sym, c)
    axs[0].set_xlabel("lag (market orders)")
    axs[0].set_ylabel("sign autocorrelation")
    axs[0].set_title("order-sign memory (log-binned), C(l) ~ l^-g", loc="left")
    axs[0].set_xlim(1, 4000)
    axs[1].set_xlabel("lag (market orders)")
    axs[1].set_ylabel("R(l) (ticks)")
    axs[1].set_title("response to one market order", loc="left")
    axs[1].set_xlim(0, 360)
    axs[2].set_xlabel("lag (market orders)")
    axs[2].set_ylabel("G(l) (ticks)")
    axs[2].set_title("propagator: impact decays", loc="left")
    axs[2].set_xlim(0, 360)
    save(fig, out_png, src)
    return res


def study_survival(d1: dict[str, Day], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4), sharey=True)
    for ax, sym in zip(axs, ["AAPL", "INTC"], strict=True):
        lt = sv.order_lifetimes(d1[sym].tape, T0, T1)
        edges = np.quantile(lt.ahead, [0, 0.25, 0.5, 0.75, 1.0])
        edges[-1] += 1
        sf = sv.fill_by_queue_position(lt, edges, [1.0, 10.0, 60.0])
        res[sym] = {
            "orders": len(lt.outcome),
            "share_filled": float(np.mean(lt.outcome == sv.FILL)),
            "share_cancelled": float(np.mean(lt.outcome == sv.CANCEL)),
            "share_censored": float(np.mean(lt.outcome == sv.CENSORED)),
            "ahead_edges": edges.tolist(),
            "count": sf.count.tolist(),
            "horizons_s": sf.horizon_s.tolist(),
            "km_fill": sf.km_fill.tolist(),
            "aj_fill": sf.aj_fill.tolist(),
            "aj_cancel": sf.aj_cancel.tolist(),
        }
        groups = [f"Q{i + 1}\n{edges[i]:.0f}-{edges[i + 1] - (1 if i == 3 else 0):.0f}" for i in range(4)]
        bars(
            ax,
            groups,
            {
                "Kaplan-Meier (cancel = censored)": list(sf.km_fill[:, 1] * 100),
                "Aalen-Johansen (cancel = competing)": list(sf.aj_fill[:, 1] * 100),
            },
            [SLOT[1], SLOT[0]],
            fmt="{:.0f}",
        )
        ax.set_xlabel("shares queued ahead on arrival (quartiles)")
        ax.set_title(f"{sym}: P(filled within 10 s)", loc="left")
    top = max(float(np.max(np.asarray(r["km_fill"])[:, 1])) for r in res.values()) * 100
    axs[0].set_ylim(0, top * 1.3)  # shared y: size it for the taller panel
    axs[0].set_ylabel("%")
    axs[1].legend(fontsize=7, loc="upper right")
    save(fig, out_png, src)
    return res


def study_queue_reactive(days: dict[tuple[str, str], Day], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.3))
    rows: dict[str, list[float]] = {"data": [], "model, pooled refill": [], "model, refill by role": []}
    acs: dict[str, list[float]] = {"data": [], "model, pooled refill": [], "model, refill by role": []}
    groups = []
    for sym in ["INTC", "CSCO"]:
        for date in ["07302019", "08302019"]:
            d = days[(date, sym)]
            mdl = qr.calibrate(d.tape, T0, T1, bin_shares=200, bins=50)
            g = d.grid(S, 1)
            fd = qr.facts_from_grid(qr.one_tick_mid(g.mid, g.spread), g.bid_sz[:, 0], g.ask_sz[:, 0], 1.0)
            sims: dict[str, list[qr.StylizedFacts]] = {"pooled": [], "split": []}
            for split in (False, True):
                for seed in range(5):
                    p = mdl.simulate(SECONDS, 1.0, seed, 50.0, split)
                    mid, qb, qa = (np.asarray(p[k], dtype=np.float64) for k in ("mid", "bid_q", "ask_q"))
                    sims["split" if split else "pooled"].append(qr.facts_from_grid(mid, qb, qa, 1.0))

            def avg(fs: list[qr.StylizedFacts], k: str) -> float:
                return float(np.mean([getattr(f, k) for f in fs]))

            facts = ("mid_changes_per_hour", "sign_ac1", "var_ratio", "mean_queue")
            res[f"{sym}_{date}"] = {
                "theta": mdl.theta,
                "bin_shares": mdl.bin_shares,
                "rates_per_s": {t: mdl.rates[i].tolist() for i, t in enumerate(qr.TYPES)},
                "time_in_bin_s": mdl.time_in_bin.tolist(),
                "data": {k: getattr(fd, k) for k in facts},
                "sim_pooled_refill": {k: avg(sims["pooled"], k) for k in facts},
                "sim_refill_by_role": {k: avg(sims["split"], k) for k in facts},
            }
            groups.append(f"{sym}\n{date[:2]}/{date[2:4]}")
            r = res[f"{sym}_{date}"]
            for key, name in [
                ("data", "data"),
                ("sim_pooled_refill", "model, pooled refill"),
                ("sim_refill_by_role", "model, refill by role"),
            ]:
                rows[name].append(r[key]["mid_changes_per_hour"])
                acs[name].append(r[key]["sign_ac1"])
            if sym == "INTC" and date == "07302019":
                q = (np.arange(mdl.bins) + 0.5) * mdl.bin_shares
                ok = mdl.time_in_bin > 60
                for i, (t, c) in enumerate(zip(("limit orders", "cancels", "market orders"), SLOT, strict=False)):
                    axs[0].plot(q[ok], mdl.rates[i][ok], color=c)
                    label_end(axs[0], q[ok], mdl.rates[i][ok], t, c)
    axs[0].set_xlabel("best-queue size (shares)")
    axs[0].set_ylabel("events per second")
    axs[0].set_title("INTC 07/30: intensities by queue", loc="left")
    axs[0].set_xlim(0, None)
    axs[0].set_xlim(right=axs[0].get_xlim()[1] * 1.35)
    bars(axs[1], groups, rows, [INK2, SLOT[1], SLOT[0]], fmt="{:.0f}")
    axs[1].set_ylabel("one-tick mid moves per hour")
    axs[1].set_title("price moves: model makes too few", loc="left")
    axs[1].legend(fontsize=6.5, loc="upper left", ncol=3)
    bars(axs[2], groups, acs, [INK2, SLOT[1], SLOT[0]], fmt="{:+.2f}")
    axs[2].axhline(0, color=INK2, lw=0.8)
    axs[2].set_ylabel("lag-1 autocorr. of move signs")
    axs[2].set_title("mean reversion: no variant fits", loc="left")
    save(fig, out_png, src)
    return res


def study_hawkes(d1: dict[str, Day], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4))
    for sym in SYMS:
        a = OPEN_NS + 6 * 1800 * S  # 12:30-13:00
        b = a + 1800 * S
        secs, marks = hawkes.flow_from_tape(d1[sym].tape, a, b, top_only=True)
        T = 1800.0
        t = time.perf_counter()
        r = hawkes.fit(secs, marks, T, dim=DIM, beta_mode="shared")
        t_exp = time.perf_counter() - t
        t = time.perf_counter()
        s = hawkes.fit_sumexp(secs, marks, T, DIM, max_iter=5000)
        t_sum = time.perf_counter() - t
        ks_e = hawkes.ks_exponential(hawkes.compensator_increments(r.params, secs, marks))
        ks_s = hawkes.ks_exponential(hawkes.sumexp_compensator_increments(s.params, secs, marks))
        res[sym] = {
            "events": len(secs),
            "exponential": {
                "loglik": r.loglik,
                "aic": r.aic,
                "ks": ks_e.statistic,
                "branching": r.params.spectral_radius(),
                "beta": float(r.params.beta[0, 0]),
                "seconds": t_exp,
                "converged": r.converged,
            },
            "sum_of_exponentials": {
                "loglik": s.loglik,
                "aic": s.aic,
                "ks": ks_s.statistic,
                "branching": s.params.spectral_radius(),
                "betas": list(s.params.betas),
                "seconds": t_sum,
                "converged": s.converged,
            },
        }
        if sym == "AAPL":
            lag = np.logspace(-5, 2, 200)
            mo_buy = FLOW_NAMES.index("MO buy")
            ke = r.params.alpha[mo_buy, mo_buy] * np.exp(-r.params.beta[mo_buy, mo_buy] * lag)
            ks = s.params.kernel(lag)[:, mo_buy, mo_buy]
            axs[0].loglog(lag, ks, color=SLOT[0])
            axs[0].loglog(lag, np.maximum(ke, 1e-12), color=SLOT[1])
            label_end(axs[0], lag[:90], ks[:90], "sum of 6 exponentials", SLOT[0])
            axs[0].annotate(
                "one exponential",
                (lag[60], ke[60]),
                xytext=(6, -2),
                textcoords="offset points",
                fontsize=7.5,
                color=INK,
            )
            axs[0].set_ylim(1e-4, None)
    axs[0].set_xlabel("lag (s)")
    axs[0].set_ylabel("kernel, MO buy -> MO buy (1/s)")
    axs[0].set_title("AAPL 07/30 12:30-13:00", loc="left")
    bars(
        axs[1],
        SYMS,
        {
            "one exponential": [res[s]["exponential"]["ks"] for s in SYMS],
            "sum of 6 exponentials": [res[s]["sum_of_exponentials"]["ks"] for s in SYMS],
        },
        [SLOT[1], SLOT[0]],
        fmt="{:.3f}",
    )
    axs[1].set_ylabel("KS distance of rescaled times")
    axs[1].set_title("goodness of fit (lower is better)", loc="left")
    axs[1].legend(fontsize=7, loc="upper left", ncol=2)
    save(fig, out_png, src)
    return res


def study_market_making(days: dict[tuple[str, str], Day], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    names = ["symmetric", "GLFT", "micro-price", "micro-price, pull threatened side"]
    pnl: dict[str, list[float]] = {n: [] for n in names}
    mk1: dict[str, list[float]] = {n: [] for n in names}
    for sym in SYMS:
        d1, d2 = days[("07302019", sym)], days[("08302019", sym)]
        sigma = an.realized_sigma(d1.ms, T0, T1)
        ik = an.calibrate_fill_intensity(d1.mo, SECONDS, np.arange(0.005, 0.0451, 0.01))
        mp = mstr.fit_microprice(d1.grid(S // 10, 1), 10, 2)
        base = {
            "start_ns": T0,
            "end_ns": T1,
            "gamma": 0.5,
            "k": ik.k,
            "A": ik.A,
            "half_spread": 0.01,
            "sigma_init": sigma,
            "maker_rebate": 0.002,
            "taker_fee": 0.003,
        }
        micro = {
            "policy": tf.Policy.MICRO_PRICE,
            "fair_adj": tuple(mp.table_dollars()),
            "imb_bins": 10,
            "spread_states": 2,
        }
        # Choose the side-pulling threshold on day 1 only.
        best_thr, best_pnl, sweep = 0.0, -np.inf, {}
        for thr in (0.001, 0.002, 0.003, 0.004):
            p = tf.run_backtest(d1.events, tf.BacktestConfig(**base, **micro, adverse_threshold=thr)).pnl  # type: ignore[arg-type]
            sweep[str(thr)] = p
            if p > best_pnl:
                best_thr, best_pnl = thr, p
        cfgs = {
            "symmetric": {"policy": tf.Policy.SYMMETRIC},
            "GLFT": {"policy": tf.Policy.GLFT},
            "micro-price": micro,
            "micro-price, pull threatened side": micro | {"adverse_threshold": best_thr},
        }
        res[sym] = {
            "calibrated_on": "07302019",
            "sigma": sigma,
            "k": ik.k,
            "A": ik.A,
            "threshold_sweep_day1": sweep,
            "threshold": best_thr,
            "test": {},
        }
        for n, extra in cfgs.items():
            r = tf.run_backtest(d2.events, tf.BacktestConfig(**base, **extra))  # type: ignore[arg-type]
            a = an.attribute_pnl(r)
            mk = an.markouts(r, d2.ms, np.array([0.1, 1.0, 10.0]))
            res[sym]["test"][n] = {
                "pnl": r.pnl,
                "fills": a.n_fills,
                "volume": a.volume,
                "spread_capture": a.spread_capture,
                "inventory_pnl": a.inventory,
                "rebates": a.rebates,
                "liquidation_cost": a.liquidation_cost,
                "pnl_per_100_shares": 100 * r.pnl / max(a.volume, 1),
                "markout_cents": {"0.1": mk[0] * 100, "1": mk[1] * 100, "10": mk[2] * 100},
            }
            pnl[n].append(100 * r.pnl / max(a.volume, 1))
            mk1[n].append(mk[1] * 100)
    fig, axs = plt.subplots(1, 2, figsize=(10.0, 3.4))
    cols = [INK2, SLOT[1], SLOT[2], SLOT[0]]
    bars(axs[0], SYMS, pnl, cols, fmt="{:.1f}")
    axs[0].axhline(0, color=INK2, lw=0.8)
    axs[0].set_ylabel("P&L per 100 shares traded ($)")
    axs[0].set_title("held-out day 08/30, after rebates and fees", loc="left")
    axs[0].legend(fontsize=6.5, loc="lower left", ncol=2)
    bars(axs[1], SYMS, mk1, cols, fmt="{:.2f}")
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_ylabel("1 s markout (cents/share)")
    axs[1].set_title("adverse selection dominates", loc="left")
    save(fig, out_png, src)
    return res


def study_transient_execution(d1: dict[str, Day], out_png: Path, src: str) -> dict[str, Any]:
    res: dict[str, Any] = {}
    T, N = 1800.0, 61
    t = np.linspace(0, T, N)
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.4), gridspec_kw={"width_ratios": [1, 1.2]})
    table: dict[str, list[float]] = {}
    for sym in SYMS:
        mo = d1[sym].mo
        P = mstr.fit_propagator(mo, 300)
        dt = SECONDS / len(mo.ts)
        qbar = float(mo.qty.mean())
        lags = np.arange(1, 301) * dt
        G = P.G[1:] / qbar
        ke = ex.fit_decay_kernel(lags, G, "exponential")
        kp = ex.fit_decay_kernel(lags, G, "power")
        vol = float(d1[sym].mo.qty.sum()) / SECONDS * T
        X = 0.05 * vol  # 5% of the half-hour's traded volume
        px = float(np.nanmedian(mo.mid_before))
        se = ex.optimal_transient_schedule(ke, X, t)
        sp = ex.optimal_transient_schedule(kp, X, t)
        twap = np.full(N, X / N)
        costs = {}
        for name, v in [
            ("TWAP", twap),
            ("optimal under exponential", se.trades),
            ("optimal under power law", sp.trades),
        ]:
            costs[name] = {
                "exponential": ex.transient_cost(ke, t, v) / (X * px) * 1e4,
                "power": ex.transient_cost(kp, t, v) / (X * px) * 1e4,
            }
        res[sym] = {
            "seconds_per_market_order": dt,
            "mean_market_order_shares": qbar,
            "exponential_kernel": {"G0": ke.G0, "decay_s": ke.scale_s},
            "power_kernel": {"G0": kp.G0, "tau0_s": kp.scale_s, "exponent": kp.exponent},
            "shares": X,
            "slices": N,
            "horizon_s": T,
            "min_eigenvalue": {"exponential": se.min_eigenvalue, "power": sp.min_eigenvalue},
            "cost_bps": costs,
        }
        # Regret when the true kernel is the power law: extra bps over the power-law optimum.
        for name in costs:
            table.setdefault(name, []).append(costs[name]["power"] - costs["optimal under power law"]["power"])
        if sym == "MSFT":
            for v, name, c in [
                (twap, "TWAP", INK2),
                (se.trades, "optimal, exponential", SLOT[1]),
                (sp.trades, "optimal, power law", SLOT[0]),
            ]:
                axs[0].plot(t / 60, 100 * v / X, color=c, marker="o", ms=2.5, lw=1.4, label=name)
            axs[0].set_yscale("log")
            axs[0].set_xlabel("minutes")
            axs[0].set_ylabel("% of order per slice")
            axs[0].set_title(f"MSFT: sell {X:,.0f} sh over 30 min", loc="left")
            axs[0].legend(fontsize=7)
    bars(axs[1], SYMS, table, [INK2, SLOT[1], SLOT[0]], fmt="{:.2f}")
    axs[1].set_ylabel("extra cost if the kernel is a power law (bps)")
    axs[1].set_title("cost of assuming exponential decay", loc="left")
    axs[1].legend(fontsize=6.5, loc="upper left")
    save(fig, out_png, src)
    return res


def fig_forecast(path_json: Path, out_png: Path, src: str) -> dict[str, Any]:
    rep = json.loads(path_json.read_text())
    syms = list(rep["symbols"])
    models = [m for m in rep["symbols"][syms[0]]["models"] if m != "class prior"]
    mat = np.array(
        [
            [
                100
                * (
                    1
                    - rep["symbols"][s]["models"][m]["log_loss"]
                    / rep["symbols"][s]["models"]["class prior"]["log_loss"]
                )
                for s in syms
            ]
            for m in models
        ]
    )
    fig, ax = plt.subplots(figsize=(6.6, 0.42 * len(models) + 1.3))
    lim = min(float(np.nanmax(np.abs(mat))), 10.0)  # colour clipped so small gains stay visible
    from matplotlib.colors import LinearSegmentedColormap

    cmap = LinearSegmentedColormap.from_list("div", ["#c62f30", "#efefef", "#1757ac"])
    ax.imshow(mat, cmap=cmap, vmin=-lim, vmax=lim, aspect="auto")
    for i in range(len(models)):
        for j in range(len(syms)):
            ax.text(
                j,
                i,
                f"{mat[i, j]:+.1f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if abs(mat[i, j]) > 0.6 * lim else INK,
            )
    ax.set_xticks(range(len(syms)), syms)
    ax.set_yticks(range(len(models)), models)
    ax.grid(False)
    ax.set_title(
        f"log-loss gain over class prior (%), {rep['horizon_steps'] * rep['step_ms'] / 1000:g} s ahead, "
        f"train {rep['train'][:2]}/{rep['train'][2:4]}, test {rep['test'][:2]}/{rep['test'][2:4]} "
        f"\n(colour capped at +/-{lim:g}%; numbers are exact)",
        loc="left",
        fontsize=8.5,
    )
    save(fig, out_png, src)
    return {"log_loss_gain_pct": {m: dict(zip(syms, mat[i].tolist(), strict=True)) for i, m in enumerate(models)}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=Path("data"))
    ap.add_argument("--out", type=Path, default=Path("docs/figures"))
    ap.add_argument("--results", type=Path, default=Path("results/real"))
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    a.results.mkdir(parents=True, exist_ok=True)
    src = "Nasdaq TotalView-ITCH 5.0, AAPL MSFT INTC CSCO, fit 07/30/2019, test 08/30/2019, 10:00-15:30 ET"
    src1 = "Nasdaq TotalView-ITCH 5.0, AAPL MSFT INTC CSCO, 07/30/2019, 10:00-15:30 ET"
    want = set(a.only) if a.only else None

    def on(name: str) -> bool:
        return want is None or name in want

    out_path = a.results / "studies.json"
    results: dict[str, Any] = json.loads(out_path.read_text()) if out_path.exists() else {}
    t_all = time.perf_counter()
    days = {(date, sym): Day(a.data_dir, date, sym) for date in ("07302019", "08302019") for sym in SYMS}
    d1 = {s: days[("07302019", s)] for s in SYMS}
    print(f"loaded and replayed 8 symbol-days in {time.perf_counter() - t_all:.1f}s", flush=True)
    if on("audit"):
        results["audit"] = study_audit(days)
    if on("ofi") or on("microprice"):
        g1 = {s: days[("07302019", s)].grid(S, 10) for s in SYMS}
        g2 = {s: days[("08302019", s)].grid(S, 10) for s in SYMS}
        if on("ofi"):
            results["ofi"] = study_ofi(g1, g2, a.out / "real_ofi.png", src)
        if on("microprice"):
            g1 = {s: days[("07302019", s)].grid(S // 10, 1) for s in SYMS}
            g2 = {s: days[("08302019", s)].grid(S // 10, 1) for s in SYMS}
            results["microprice"] = study_microprice(g1, g2, a.out / "real_microprice.png", src)
    if on("volatility"):
        results["volatility"] = study_volatility(d1, a.out / "real_volatility.png", src1)
    if on("propagator"):
        results["propagator"] = study_propagator(d1, a.out / "real_propagator.png", src1)
    if on("survival"):
        results["survival"] = study_survival(
            d1, a.out / "real_survival.png", src1.replace("AAPL MSFT INTC CSCO", "AAPL INTC")
        )
    if on("queue_reactive"):
        results["queue_reactive"] = study_queue_reactive(
            days,
            a.out / "real_queue_reactive.png",
            "Nasdaq TotalView-ITCH 5.0, INTC and CSCO, 10:00-15:30 ET; model averaged over 5 seeds",
        )
    if on("hawkes"):
        results["hawkes_kernels"] = study_hawkes(
            d1, a.out / "real_hawkes_kernels.png", src1.replace("10:00-15:30", "12:30-13:00")
        )
    if on("market_making"):
        results["market_making"] = study_market_making(days, a.out / "real_market_making.png", src)
    if on("transient"):
        results["transient_execution"] = study_transient_execution(d1, a.out / "real_transient_execution.png", src1)
    fc = a.results / "forecast.json"
    if on("forecast") and fc.exists():
        results["forecast"] = fig_forecast(fc, a.out / "real_forecast.png", src)
    results["seconds"] = time.perf_counter() - t_all
    out_path.write_text(json.dumps(results, indent=2, default=float))
    print("wrote", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
