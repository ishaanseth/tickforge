"""Round 50: four stock-futures signals combined (docs/round50_plan.md), idea 114.

Round 10's monthly long-short book of stock futures, scored by the plain average of four rank scores: round 15's
60-day betting against beta and lottery stocks, round 47's residual momentum and round 49's residual reversal.

Usage: python r50.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r15
import r35
import r47
import r49
from r3common import ROOT, Point, excess_over_market, save, summarise
from r9 import DATA9
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid
from scipy.stats import rankdata

OUT50 = ROOT / "results" / "round50"
N_TESTS50 = 114  # 113 tests in rounds 1 to 49 and the fund test, 1 idea here
ALPHA50 = 0.05 / N_TESTS50
BETA_WINDOW = 60

Part = Callable[[Here, str], float]


def combine(table: dict[str, list[float]]) -> dict[str, float]:
    """The average over columns of each row's rank divided by the row count, among rows with every value finite;
    ties share their average rank."""
    syms = sorted(s for s, v in table.items() if v and all(math.isfinite(x) for x in v))
    if not syms:
        return {}
    m = np.array([table[s] for s in syms], dtype=np.float64)
    ranks = np.column_stack([rankdata(m[:, k]) for k in range(m.shape[1])]) / len(syms)
    return {s: float(v) for s, v in zip(syms, ranks.mean(axis=1), strict=True)}


def make_idea(panel: Any, cols: dict[tuple[int, str], int]) -> Idea10:
    pos = {int(d): k for k, d in enumerate(panel.dates.tolist())}

    def on_panel(fn: Callable[[Any, int, int], float]) -> Part:
        def part(h: Here, sym: str) -> float:
            d = int(h.c.days[h.t])
            i, j = pos.get(d), cols.get((d, sym), -1)
            return math.nan if i is None or j < 0 else fn(panel, i, j)

        return part

    parts: list[Part] = [
        lambda h, s: r15.beta(h, s, {"window": BETA_WINDOW}),
        lambda h, s: r15.lottery(h, s, {}),
        on_panel(r47.resid_score),
        on_panel(r49.reversal_score),
    ]
    seen: dict[int, dict[str, float]] = {}

    def combined(h: Here, sym: str, q: Point) -> float:
        if h.t not in seen:
            seen[h.t] = combine({s: [f(h, s) for f in parts] for s in sorted(h.c.fut[h.t])})
        return seen[h.t].get(sym, math.nan)

    return Idea10(combined, grid(n=(10, 20)))


def check50(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    counts = [sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def setup() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    import r8

    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for p in ps:
        need.setdefault(int(c.days[p.signal]), set()).update(c.fut[p.signal])
    cols = r35.columns(panel, need, DATA9 / "cols50.pkl")
    return c, ps, moves, {"combined": make_idea(panel, cols)}


def main(stage: str) -> None:
    OUT50.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup()
    if stage == "check":
        out = check50(c, ps, moves, ideas["combined"])
        save(OUT50 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT50 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        res = r10.fit10("combined", c, ps, moves, {}, ideas)
        save(OUT50 / "combined_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT50 / "frozen.json", {"combined": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["combined"].grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, ideas["combined"], q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT50 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT50 / "frozen.json").read_text())["combined"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("combined", rule, c, ps, moves, ideas, ALPHA50)
        save(OUT50 / "combined_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
