"""Regenerates every figure in docs/figures and every number in results/*.json.

    python scripts/make_figures.py                       # synthetic market (always available)
    python scripts/make_figures.py --source real --symbol AAPL   # after `make data`

All numbers come from the run itself; nothing is typed in by hand.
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
from matplotlib.colors import LinearSegmentedColormap

import tickforge as tf
from tickforge import analysis, hawkes, quoting
from tickforge._dtypes import OPEN_NS, SELL
from tickforge.execution import ACModel, integer_schedule
from tickforge.flow import DIM, FLOW_NAMES, FlowParams

S = 10**9
# Validated reference palette (categorical slots 1-3, text inks, blue sequential ramp).
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUES = LinearSegmentedColormap.from_list(
    "tf_blues", ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
)
RedBlue = LinearSegmentedColormap.from_list("tf_div", ["#1757ac", "#efefef", "#c62f30"])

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


def hhmm(ns: float) -> str:
    s = int(ns // S)
    return f"{s // 3600:02d}:{(s // 60) % 60:02d}"


def save(fig: Any, path: Path, source: str | None = None) -> None:
    if source:
        fig.suptitle(source, x=0.01, ha="left", fontsize=8.5, color=INK2)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("wrote", path)


# ---------------------------------------------------------------------------
def fig_book(events: Records, t0: int, label: str, path: Path) -> dict[str, Any]:
    """Depth heatmap (shares per price tick relative to the touch) over 5 minutes."""
    L = 12
    grid = t0 + np.arange(0, 300) * S
    snap = tf.book_snapshots(events, grid, levels=L)
    bid_px, bid_q = snap[:, :L], snap[:, L : 2 * L]
    ask_px, ask_q = snap[:, 2 * L : 3 * L], snap[:, 3 * L :]
    tick = 100
    lo = int(np.min(bid_px[bid_px > 0])) - tick
    hi = int(np.max(ask_px)) + tick
    nlev = (hi - lo) // tick + 1
    img = np.zeros((nlev, len(grid)))
    for side_px, side_q in ((bid_px, bid_q), (ask_px, ask_q)):
        r = (side_px - lo) // tick
        for c in range(len(grid)):
            ok = side_px[c] > 0
            img[r[c][ok], c] += side_q[c][ok]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    cap = np.percentile(img[img > 0], 98)
    im = ax.imshow(
        np.minimum(img, cap),
        aspect="auto",
        origin="lower",
        cmap=BLUES,
        extent=(0, len(grid), lo / 1e4, hi / 1e4),
    )
    ax.plot(np.arange(len(grid)) + 0.5, bid_px[:, 0] / 1e4, color=C2, lw=1.2, label="best bid")
    ax.plot(np.arange(len(grid)) + 0.5, ask_px[:, 0] / 1e4, color=INK, lw=1.2, label="best ask")
    ax.set_xlabel(f"seconds after {hhmm(t0)}")
    ax.set_ylabel("price ($)")
    ax.set_title("resting shares by price level", loc="left")
    ax.grid(False)
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncols=2, borderaxespad=0.2)
    cb = fig.colorbar(im, ax=ax, pad=0.01)
    cb.set_label("shares (capped at p98)")
    save(fig, path, label)
    spread = (ask_px[:, 0] - bid_px[:, 0]) / tick
    return {
        "median_spread_ticks": float(np.median(spread)),
        "mean_top_depth": float(np.mean(bid_q[:, 0] + ask_q[:, 0]) / 2),
    }


# ---------------------------------------------------------------------------
def fig_hawkes(
    tape: Records, windows: list[tuple[int, int]], label: str, path: Path, truth: FlowParams | None, top_only: bool
) -> dict[str, Any]:
    out: dict[str, Any] = {"windows": []}
    fits = []
    for a, b in windows:
        secs, marks = hawkes.flow_from_tape(tape, a, b, top_only=top_only)
        T = (b - a) / S
        t_start = time.perf_counter()
        r = hawkes.fit(secs, marks, T, dim=DIM, beta_mode="shared")
        fit_s = time.perf_counter() - t_start
        _, ll_pois = hawkes.fit_poisson(marks, T, DIM)
        ks_h = hawkes.ks_exponential(hawkes.compensator_increments(r.params, secs, marks))
        rates = np.bincount(marks, minlength=DIM) / T
        pois = FlowParams(mu=rates, alpha=np.zeros((DIM, DIM)), beta=np.ones((DIM, DIM)))
        ks_p = hawkes.ks_exponential(hawkes.compensator_increments(pois, secs, marks))
        fits.append((r, secs, marks, pois))
        out["windows"].append(
            {
                "start": hhmm(a),
                "end": hhmm(b),
                "events": len(secs),
                "converged": r.converged,
                "fit_seconds": fit_s,
                "loglik": r.loglik,
                "loglik_poisson": ll_pois,
                "aic_hawkes": r.aic,
                "aic_poisson": 2 * DIM - 2 * ll_pois,
                "branching_ratio": r.params.spectral_radius(),
                "beta": float(r.params.beta[0, 0]),
                "ks_hawkes": ks_h.statistic,
                "ks_hawkes_p": ks_h.pvalue,
                "ks_poisson": ks_p.statistic,
                "ks_poisson_p": ks_p.pvalue,
            }
        )
    r0, secs0, marks0, pois0 = fits[len(fits) // 2]
    fig, axs = plt.subplots(1, 3, figsize=(9.9, 3.3))
    mats = [(r0.params.branching_matrix(), "fitted alpha/beta")]
    if truth is not None:
        mats.insert(0, (truth.branching_matrix(), "true alpha/beta"))
    vmax = max(float(m.max()) for m, _ in mats)
    for ax, (mat, title) in zip(axs, mats, strict=False):
        ax.imshow(mat, cmap=BLUES, vmin=0, vmax=vmax)
        for i in range(DIM):
            for j in range(DIM):
                ax.text(
                    j,
                    i,
                    f"{mat[i, j]:.2f}",
                    ha="center",
                    va="center",
                    fontsize=6.5,
                    color="white" if mat[i, j] > 0.6 * vmax else INK,
                )
        ax.set_xticks(range(DIM), FLOW_NAMES, rotation=60, fontsize=7)
        ax.set_yticks(range(DIM), FLOW_NAMES, fontsize=7)
        ax.set_xlabel("source event j")
        ax.set_ylabel("target event i")
        ax.set_title(
            title if truth is not None else f"{title}, {out['windows'][len(fits) // 2]['start']} window", loc="left"
        )
        ax.grid(False)
    if truth is None:
        ax = axs[1]
        x = np.arange(len(windows))
        ax.plot(x, [w["branching_ratio"] for w in out["windows"]], color=C1, marker="o", ms=4)
        ax.set_xticks(x[::2], [w["start"] for w in out["windows"]][::2], rotation=45)
        ax.set_ylabel("spectral radius of alpha/beta")
        ax.set_title("endogeneity per 30-min window", loc="left")
    ax = axs[2]
    inc_h = np.sort(hawkes.compensator_increments(r0.params, secs0, marks0))
    inc_p = np.sort(hawkes.compensator_increments(pois0, secs0, marks0))
    q = -np.log(1 - (np.arange(1, len(inc_h) + 1) - 0.5) / len(inc_h))
    ax.plot(q, inc_p, color=C2, label="Poisson")
    ax.plot(q, inc_h, color=C1, label="Hawkes")
    lim = float(np.quantile(q, 0.999))
    ax.plot([0, lim], [0, lim], color=INK2, lw=1, ls="--")
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim * 1.6)
    ax.set_xlabel("Exp(1) quantile")
    ax.set_ylabel("compensator increment")
    ax.set_title("time-rescaling QQ", loc="left")
    ax.legend()
    save(fig, path, label)
    if truth is not None:
        out["true_branching_ratio"] = truth.spectral_radius()
        out["max_abs_error_branching"] = float(np.max(np.abs(r0.params.branching_matrix() - truth.branching_matrix())))
    return out


# ---------------------------------------------------------------------------
def fig_quotes(sigma: float, gamma: float, k: float, A: float, label: str, path: Path) -> dict[str, Any]:
    Q = 10
    g = quoting.GLFTExact(sigma=sigma, gamma=gamma, k=k, A=A, Q=Q)
    bid, ask = g.stationary_quotes()
    q = g.q
    asym = np.array([quoting.glft_asymptotic(float(x), sigma, gamma, k, A) for x in q])
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    ax.plot(q[:-1], bid[:-1] * 100, color=C1, label="bid, exact")
    ax.plot(q[1:], ask[1:] * 100, color=C2, label="ask, exact")
    ax.plot(q, asym[:, 0] * 100, color=C1, ls="--", lw=1.2, label="bid, closed form")
    ax.plot(q, asym[:, 1] * 100, color=C2, ls="--", lw=1.2, label="ask, closed form")
    ax.set_xlabel("inventory q (lots)")
    ax.set_ylabel("distance from mid (cents)")
    ax.set_title("GLFT quotes: exact finite-inventory solution vs closed form", loc="left")
    ax.legend(ncols=2)
    save(
        fig,
        path,
        f"{label}; calibrated sigma {sigma:.4f} USD/sqrt(s), k {k:.0f}/USD, A {A:.2f}/s\n"
        f"gamma {gamma}, inventory limit {Q} lots",
    )
    inner = slice(Q - 3, Q + 4)
    rel = np.abs(asym[inner, 0] - bid[inner]) / bid[inner]
    return {"max_rel_gap_abs_q_le_3": float(rel.max()), "half_spread_q0_cents": float(bid[Q] * 100)}


# ---------------------------------------------------------------------------
def fig_backtest(
    events: Records, ms: analysis.MidSeries, t0: int, t1: int, params: dict[str, float], label: str, path: Path
) -> dict[str, Any]:
    pols = [
        (tf.Policy.SYMMETRIC, "symmetric (1 tick)", C2),
        (tf.Policy.AVELLANEDA_STOIKOV, "Avellaneda-Stoikov", C3),
        (tf.Policy.GLFT, "GLFT", C1),
    ]
    res: dict[str, Any] = {}
    fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.3), gridspec_kw={"width_ratios": [1.7, 1]})
    horizons = np.array([0.0, 0.1, 0.5, 1, 2, 5, 10, 30, 60])
    for pol, name, color in pols:
        cfg = tf.BacktestConfig(
            start_ns=t0,
            end_ns=t1,
            policy=pol,
            gamma=params["gamma"],
            k=params["k"],
            A=params["A"],
            half_spread=0.01,
            sigma_init=params["sigma"],
            maker_rebate=params["rebate"],
            taker_fee=params["fee"],
        )
        t_start = time.perf_counter()
        r = tf.run_backtest(events, cfg)
        run_s = time.perf_counter() - t_start
        m = r.marks
        mtm = m["cash"] + m["inventory"] * m["mid"]
        axs[0].plot((m["ts"] - t0) / S / 60, mtm, color=color, lw=1.5, label=name)
        mk = analysis.markouts(r, ms, horizons)
        axs[1].plot(horizons, mk * 100, color=color, marker="o", ms=3, label=name)
        att = analysis.attribute_pnl(r)
        res[pol.name] = {
            "pnl": r.pnl,
            "fills": att.n_fills,
            "volume": att.volume,
            "spread_capture": att.spread_capture,
            "inventory_pnl": att.inventory,
            "rebates": att.rebates,
            "liquidation_cost": att.liquidation_cost,
            "final_inventory_before_liquidation": r.final_inventory,
            "max_abs_inventory": int(np.max(np.abs(m["inventory"]))) if len(m) else 0,
            "pnl_per_share": r.pnl / max(att.volume, 1),
            "markout_cents": dict(zip(map(str, horizons), (mk * 100).tolist(), strict=True)),
            "seconds": run_s,
        }
    axs[0].axhline(0, color=INK2, lw=0.8)
    axs[0].set_xlabel("minutes")
    axs[0].set_ylabel("mark-to-market P&L ($)")
    axs[0].set_title("queue-aware backtest, 100 us latency, 100-share lots", loc="left")
    axs[0].legend()
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_xscale("symlog", linthresh=0.1)
    axs[1].set_xlim(0, horizons[-1] * 1.1)
    axs[1].set_xlabel("seconds after fill")
    axs[1].set_ylabel("markout (cents/share)")
    axs[1].set_title("markouts vs mid", loc="left")
    save(fig, path, label)
    return res


# ---------------------------------------------------------------------------
def fig_execution(
    events: Records, starts: npt.NDArray[np.int64], sigma: float, label: str, path: Path
) -> dict[str, Any]:
    X, N, horizon = 20_000, 20, 600.0
    tau = horizon / N
    # Calibrate linear temporary impact from the book itself: cost per share of
    # an immediate sell of n shares vs the pre-trade mid, over random times.
    rng = np.random.default_rng(0)
    probe_t = np.sort(rng.choice(np.arange(starts.min(), starts.max() + int(horizon * S), S), 400, replace=False))
    sizes = np.array([200, 500, 1000, 2000, 4000])
    costs = []
    for n in sizes:
        f = tf.run_schedule(events, SELL, probe_t, np.full(len(probe_t), n))
        ok = f["filled"] == n
        costs.append(np.mean(f["mid"][ok] - f["avg_price"][ok]))
    slope, eps = np.polyfit(sizes, costs, 1)
    eta = max(slope * tau, 1e-9)
    model = ACModel(X=X, T=horizon, N=N, sigma=sigma, eta=eta, epsilon=max(eps, 0.0))
    lams = np.array([0.0, 1e-7, 1e-6, 3e-6, 1e-5, 3e-5])
    per_lam = []
    for lam in lams:
        sched = integer_schedule(model.trades(lam), lot=100)
        per = []
        for s0 in starts:
            times = s0 + (np.arange(N) * tau * S).astype(np.int64)
            f = tf.run_schedule(events, SELL, times, sched)
            arrival = f["mid"][0]
            proceeds = float(np.sum(f["filled"] * f["avg_price"]))
            per.append((arrival * f["filled"].sum() - proceeds) / f["filled"].sum())
        per_lam.append(per)
    sf = np.array(per_lam) * 100  # cents/share, shape (lambda, start)
    diff = sf[1:] - sf[0]  # paired against TWAP on the same start times
    d_mean, d_se = diff.mean(axis=1), diff.std(axis=1, ddof=1) / np.sqrt(len(starts))
    pred = np.array([model.expected_cost(v) - model.expected_cost(0.0) for v in lams[1:]]) / X * 100
    cost_m, std_m = model.frontier(np.logspace(-8, -4, 40))
    fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.3))
    axs[0].plot(std_m / X * 100, cost_m / X * 100, color=C1)
    for lam in lams[1:]:
        axs[0].plot(model.variance(lam) ** 0.5 / X * 100, model.expected_cost(lam) / X * 100, "o", color=C1, ms=4)
    tw = (model.variance(0) ** 0.5 / X * 100, model.expected_cost(0) / X * 100)
    axs[0].plot(*tw, "o", color=C2, ms=6)
    axs[0].annotate("TWAP", tw, textcoords="offset points", xytext=(-30, 4), color=INK2)
    axs[0].set_xlabel("std of cost (cents/share)")
    axs[0].set_ylabel("expected cost (cents/share)")
    axs[0].set_title("Almgren-Chriss frontier, impact fitted to the book", loc="left")
    x = np.arange(len(lams) - 1)
    axs[1].errorbar(x - 0.08, d_mean, yerr=1.96 * d_se, fmt="o", color=C1, ms=5, capsize=3, label="replayed (95% CI)")
    axs[1].plot(x + 0.08, pred, "s", color=C2, ms=5, label="model expectation")
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_xticks(x, [f"{v:.0e}" for v in lams[1:]])
    axs[1].set_xlabel("risk aversion lambda")
    axs[1].set_ylabel("shortfall minus TWAP (cents/share)")
    axs[1].set_title(f"replayed: sell {X:,} sh in {horizon:.0f} s, {len(starts)} start times", loc="left")
    axs[1].legend()
    save(fig, path, label)
    return {
        "X": X,
        "N": N,
        "horizon_s": horizon,
        "eta": float(eta),
        "epsilon": float(eps),
        "sigma": sigma,
        "starts": len(starts),
        "impact_probe_sizes": sizes.tolist(),
        "impact_probe_cost_dollars": [float(c) for c in costs],
        "shortfall_cents_mean": {
            ("TWAP" if v == 0 else f"{v:.0e}"): float(m) for v, m in zip(lams, sf.mean(axis=1), strict=True)
        },
        "minus_twap_cents": {
            f"{v:.0e}": [float(m), float(e), float(p_)]
            for v, m, e, p_ in zip(lams[1:], d_mean, d_se, pred, strict=True)
        },
    }


# ---------------------------------------------------------------------------
def fig_queue(tape: Records, label: str, path: Path) -> dict[str, Any]:
    bins = np.array([0, 1, 200, 500, 1000, 2000, 4000, 8000, 16000])
    c = analysis.queue_fill_probability(tape, bins)
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    ok = c.count >= 30
    lbl = [f"{int(b)}" if hi - b == 1 else f"{int(b)}-{int(hi) - 1}" for b, hi in itertools.pairwise(bins)]
    lbl.append(f"{int(bins[-1])}+")
    x = np.arange(len(bins))[ok]
    ax.bar(x, c.fill_prob[ok], color=C1, width=0.6)
    for xi, p, n in zip(x, c.fill_prob[ok], c.count[ok], strict=True):
        ax.text(xi, p + 0.01, f"n={n}", ha="center", fontsize=6.5, color=INK2)
    ax.set_xticks(x, [lbl[i] for i in np.flatnonzero(ok)], rotation=20)
    ax.set_xlabel("shares queued ahead on arrival")
    ax.set_ylabel("P(order trades before it leaves)")
    ax.set_title("queue position vs fill probability", loc="left")
    save(fig, path, label)
    return {
        "bins": bins.tolist(),
        "fill_prob": [None if np.isnan(p) else p for p in c.fill_prob],
        "count": c.count.tolist(),
    }


# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["synthetic", "real"], default="synthetic")
    ap.add_argument("--symbol", default="AAPL")
    ap.add_argument("--date", default="07302019")
    ap.add_argument("--data-dir", type=Path, default=Path("data"))
    ap.add_argument("--out", type=Path, default=Path("docs/figures"))
    ap.add_argument("--results", type=Path, default=Path("results"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    a.results.mkdir(parents=True, exist_ok=True)

    truth: FlowParams | None
    if a.source == "synthetic":
        truth = tf.default_flow()
        mkt = tf.SyntheticMarket(horizon_s=3600.0, seed=2026)
        events = mkt.generate()
        label, tag = "simulated market (Hawkes, seed 2026)", "synthetic"
        t0, t1 = OPEN_NS, OPEN_NS + 3600 * S
        hawkes_windows = [(t0, t1)]
        exec_starts = t0 + np.arange(0, 3000, 60) * S
        top_only = False
    else:
        truth = None
        events = tf.read_events(a.data_dir / f"{a.date}_{a.symbol}.tfev")
        label, tag = f"{a.symbol} {a.date[:2]}/{a.date[2:4]}/{a.date[4:]}", a.symbol.lower()
        t0, t1 = OPEN_NS + 30 * 60 * S, OPEN_NS + 360 * 60 * S  # 10:00-15:30
        hawkes_windows = [(OPEN_NS + i * 1800 * S, OPEN_NS + (i + 1) * 1800 * S) for i in range(13)]
        exec_starts = t0 + np.arange(0, 330 * 60 - 600, 300) * S
        top_only = True

    t_start = time.perf_counter()
    stats, tape = tf.replay(events)
    replay_s = time.perf_counter() - t_start
    results: dict[str, Any] = {"source": label, "events": len(events), "replay": stats, "replay_seconds": replay_s}
    ms = analysis.mid_series(tape)
    reg = analysis.regular(tape)
    sigma = analysis.realized_sigma(ms, t0, t1)
    mo = analysis.market_orders(reg[(reg["ts"] >= t0) & (reg["ts"] < t1)])
    ik = analysis.calibrate_fill_intensity(mo, (t1 - t0) / S, np.arange(0.005, 0.0451, 0.01))
    params = {"sigma": sigma, "k": ik.k, "A": ik.A, "gamma": 0.5, "rebate": 0.0020, "fee": 0.0030}
    results["calibration"] = {
        "sigma_dollars_per_sqrt_s": sigma,
        "A_per_s": ik.A,
        "k_per_dollar": ik.k,
        "depths": ik.depths.tolist(),
        "rates": ik.rates.tolist(),
        "market_orders": len(mo.ts),
        "gamma_used": params["gamma"],
        "maker_rebate": params["rebate"],
        "taker_fee": params["fee"],
    }
    print(json.dumps(results["calibration"], indent=1))
    results["book"] = fig_book(events, t0 + 60 * S, label, a.out / f"{tag}_book.png")
    results["hawkes"] = fig_hawkes(tape, hawkes_windows, label, a.out / f"{tag}_hawkes.png", truth, top_only)
    results["glft"] = fig_quotes(sigma, params["gamma"], ik.k, ik.A, label, a.out / f"{tag}_glft.png")
    results["backtest"] = fig_backtest(events, ms, t0, t1, params, label, a.out / f"{tag}_backtest.png")
    results["execution"] = fig_execution(events, exec_starts, sigma, label, a.out / f"{tag}_execution.png")
    results["queue"] = fig_queue(reg, label, a.out / f"{tag}_queue.png")
    (a.results / f"{tag}.json").write_text(json.dumps(results, indent=2, default=float))
    print("wrote", a.results / f"{tag}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
