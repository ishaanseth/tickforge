"""Round 55: signal weights learned from past months (docs/round55_plan.md), idea 119.

Round 10's monthly long-short book of stock futures, scored by four signals' centred ranks (round 50's signals)
weighted by the average of every earlier period's cross-sectional regression slopes. Judged with no market
adjustment.

Usage: python r55.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import r10
import r15
import r35
import r47
import r49
from r3common import ROOT, save, summarise
from r9 import DATA9
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Moves, Period10
from scipy.stats import rankdata

OUT55 = ROOT / "results" / "round55"
N_TESTS55 = 119  # 118 tests in rounds 1 to 54 and the fund test, 1 idea here
ALPHA55 = 0.05 / N_TESTS55
NS = (10, 20)
WARMUP = 12
MIN_REG = 20  # stocks needed for a period's regression
TEST55 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
NAMES = ("against_beta", "lottery", "resid_mom", "resid_rev")

Part = Callable[[Here, str], float]


def centred_ranks(table: dict[str, list[float]]) -> dict[str, np.ndarray]:
    """Each column's rank over the row count, less one half, among rows with every value finite."""
    syms = sorted(s for s, v in table.items() if v and all(math.isfinite(x) for x in v))
    if not syms:
        return {}
    m = np.array([table[s] for s in syms], dtype=np.float64)
    ranks = np.column_stack([rankdata(m[:, k]) for k in range(m.shape[1])]) / len(syms) - 0.5
    return {s: ranks[i] for i, s in enumerate(syms)}


def slopes(ranks: dict[str, np.ndarray], ret: dict[str, float]) -> np.ndarray | None:
    """OLS slopes (no constant reported) of returns on the ranks across stocks in both; None if too few."""
    syms = sorted(set(ranks) & set(ret))
    if len(syms) < MIN_REG:
        return None
    x = np.column_stack([np.ones(len(syms)), np.array([ranks[s] for s in syms])])
    y = np.array([ret[s] for s in syms])
    b, *_ = np.linalg.lstsq(x, y, rcond=None)
    out: np.ndarray = b[1:]
    return out


def learned_weights(history: list[np.ndarray | None]) -> list[np.ndarray | None]:
    """For each period, the mean of the slopes of every earlier period that had them, once there are WARMUP."""
    out: list[np.ndarray | None] = []
    seen: list[np.ndarray] = []
    for b in history:
        out.append(np.mean(seen, axis=0) if len(seen) >= WARMUP else None)
        if b is not None:
            seen.append(b)
    return out


def score(ranks: dict[str, np.ndarray], w: np.ndarray) -> dict[str, float]:
    return {s: float(r @ w) for s, r in ranks.items()}


def make_parts(panel: Any, cols: dict[tuple[int, str], int]) -> list[Part]:
    pos = {int(d): k for k, d in enumerate(panel.dates.tolist())}

    def on_panel(fn: Callable[[Any, int, int], float]) -> Part:
        def part(h: Here, sym: str) -> float:
            d = int(h.c.days[h.t])
            i, j = pos.get(d), cols.get((d, sym), -1)
            return math.nan if i is None or j < 0 else fn(panel, i, j)

        return part

    return [
        lambda h, s: r15.beta(h, s, {"window": 60}),
        lambda h, s: r15.lottery(h, s, {}),
        on_panel(r47.resid_score),
        on_panel(r49.reversal_score),
    ]


@dataclass
class Run55:
    months: np.ndarray
    net: np.ndarray
    mkt: np.ndarray
    traded: np.ndarray  # bool, the period was traded
    weights: list[np.ndarray | None]


def run55(c: Ctx10, ps: list[Period10], moves: Moves, ranks: list[dict[str, np.ndarray]], n: int) -> Run55:
    """Every period from the first; a period without weights or enough stocks counts as zero and as skipped."""
    cost = r10.side_cost10(c.cost_scale)
    mk = r10.market_by_period(c, ps)
    ws = learned_weights([slopes(rk, moves.ret.get(p.month, {})) for p, rk in zip(ps, ranks, strict=True)])
    rows = []
    for p, rk, w in zip(ps, ranks, ws, strict=True):
        held = moves.ret.get(p.month, {})
        pick = None if w is None else r10.long_short10(score(rk, w), held, n)
        if pick is None:
            rows.append((p.month, 0.0, mk[p.month], 0.0))
            continue
        lg = float(np.mean([held[s] for s in pick[0]])) - cost
        sh = -float(np.mean([held[s] for s in pick[1]])) - cost
        rows.append((p.month, lg + sh, mk[p.month], 1.0))
    a = np.array(rows, dtype=np.float64).reshape(-1, 4)
    return Run55(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3] > 0, ws)


def window(r: Run55, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    k = (r.months >= lo) & (r.months <= hi)
    return r.months[k], r.net[k], r.mkt[k]


def setup() -> tuple[Ctx10, list[Period10], Moves, list[dict[str, np.ndarray]]]:
    import r8

    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for p in ps:
        need.setdefault(int(c.days[p.signal]), set()).update(c.fut[p.signal])
    cols = r35.columns(panel, need, DATA9 / "cols55.pkl")
    parts = make_parts(panel, cols)
    ranks = []
    for p in ps:
        h = Here(c, p.signal, p.expiry)
        ranks.append(centred_ranks({s: [f(h, s) for f in parts] for s in sorted(c.fut[p.signal])}))
    return c, ps, moves, ranks


def fit_rows(c: Ctx10, ps: list[Period10], moves: Moves, ranks: list[dict[str, np.ndarray]]) -> list[dict[str, Any]]:
    rows = []
    for n in NS:
        r = run55(c, ps, moves, ranks, n)
        live = np.array([w is not None for w in r.weights]) & (r.months >= FIT10[0]) & (r.months <= FIT10[1])
        m, x, mk = r.months[live], r.net[live], r.mkt[live]
        s = summarise(m, x)
        skipped = int((~r.traded[live]).sum())
        share = skipped / max(len(m), 1)
        ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and share <= MAX_SKIP_FIT)
        beta = float(np.cov(x, mk)[0, 1] / np.var(mk, ddof=1)) if len(x) > 2 else math.nan
        rows.append({"n": n, **s, "beta": beta, "skipped": skipped, "skipped_share": share, "qualifies": ok})
    return rows


def main(stage: str) -> None:
    OUT55.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ranks = setup()
    fit_ps = [k for k, p in enumerate(ps) if FIT10[0] <= p.month <= FIT10[1]]
    if stage == "check":
        counts = [sum(1 for s in ranks[k] if s in moves.ret.get(ps[k].month, {})) for k in fit_ps]
        short = sum(1 for v in counts if v < MIN_MULT * 20) / max(len(counts), 1)
        out = {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
               "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip
        save(OUT55 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT55 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage in ("fit", "gross"):
        cc = replace(c, cost_scale=0.0) if stage == "gross" else c
        rows = fit_rows(cc, ps, moves, ranks)
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT55 / "gross.json", [{"n": w["n"], "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                        for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen = None if best is None else {k: best[k] for k in ("n", "sharpe", "t_nw", "ann_return")}
            ws = run55(c, ps, moves, ranks, NS[0]).weights
            last = next((w for w, p in zip(ws[::-1], ps[::-1], strict=True) if p.month <= FIT10[1]), None)
            save(OUT55 / "fit.json", {"grid": rows, "weights_end_2020": None if last is None else
                                      dict(zip(NAMES, last.tolist(), strict=True))})  # fmt: skip
            save(OUT55 / "frozen.json", {"learned": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["n"], w["months"], round(w["ann_return"], 4), round(w["t_nw"], 2), w["years_up"], w["years"],
                  w["skipped"], round(w["beta"], 2))  # fmt: skip
    elif stage == "test":
        rule = json.loads((OUT55 / "frozen.json").read_text())["learned"]
        if rule is None:
            raise SystemExit("nothing frozen")
        n = int(rule["n"])
        r = run55(c, ps, moves, ranks, n)
        m, x, mk = window(r, *TEST55)
        s = summarise(m, x)
        r2 = run55(replace(c, cost_scale=2.0), ps, moves, ranks, n)
        checks: dict[str, Any] = {"double_costs": {k: summarise(*window(r2, *TEST55)[:2])[k] for k in KEEP}}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: summarise(*window(r, lo, hi)[:2])[k] for k in KEEP}
        checks["beta"] = float(np.cov(x, mk)[0, 1] / np.var(mk, ddof=1))
        in_test = [w for w, mo in zip(r.weights, r.months, strict=True) if TEST55[0] <= mo <= TEST55[1]]
        checks["weights_first"] = dict(zip(NAMES, in_test[0].tolist(), strict=True)) if in_test[0] is not None else None
        checks["weights_last"] = (
            dict(zip(NAMES, in_test[-1].tolist(), strict=True)) if in_test[-1] is not None else None
        )
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA55)
        res = {"rule": rule, **s, "bar": ALPHA55, "passes": passes, "checks": checks,
               "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT55 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
