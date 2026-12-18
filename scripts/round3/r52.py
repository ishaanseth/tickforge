"""Round 52: plain momentum in stock futures (docs/round52_plan.md), idea 116.

Round 10's monthly long-short book of stock futures, scored by the share's compounded return over the 231 trading
days that end 21 trading days before the signal day.

Usage: python r52.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
from r3common import ROOT, Point, excess_over_market, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid
from r15 import MIN_SHARE, past

OUT52 = ROOT / "results" / "round52"
N_TESTS52 = 116  # 115 tests in rounds 1 to 51 and the fund test, 1 idea here
ALPHA52 = 0.05 / N_TESTS52
WINDOW = 231
SKIP = 21


def momentum(h: Here, sym: str, q: Point) -> float:
    """The share's compounded return over the WINDOW trading days ending SKIP trading days before the signal."""
    r = past(h.c, sym, h.t - SKIP, WINDOW)
    if r is None or h.t - SKIP < 0:
        return math.nan
    ok = np.isfinite(r)
    if ok.sum() < MIN_SHARE * WINDOW:
        return math.nan
    return float(np.prod(1.0 + r[ok]) - 1.0)


def check52(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    counts = [sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def setup() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    return c, ps, r10.stock_moves(c, ps), {"momentum": Idea10(momentum, grid(n=(10, 20)))}


def main(stage: str) -> None:
    OUT52.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup()
    if stage == "check":
        out = check52(c, ps, moves, ideas["momentum"])
        save(OUT52 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT52 / "data_check.json").read_text())["passes_plan_check"]:
        # the plan: a failed data check drops the N = 20 point, which is still counted
        ideas["momentum"] = replace(ideas["momentum"], grid=[q for q in ideas["momentum"].grid if q["n"] != 20])
    if stage == "fit":
        res = r10.fit10("momentum", c, ps, moves, {}, ideas)
        save(OUT52 / "momentum_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT52 / "frozen.json", {"momentum": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["momentum"].grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, ideas["momentum"], q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT52 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT52 / "frozen.json").read_text())["momentum"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("momentum", rule, c, ps, moves, ideas, ALPHA52)
        save(OUT52 / "momentum_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
