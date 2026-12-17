"""Round 30: buy the least liquid stock futures, sell the most liquid (docs/round30_plan.md).

Round 10's monthly long-short book of stock futures, scored by Amihud's (2002) illiquidity on each future's own share:
the mean of the day's absolute return over the rupees traded, over the last HISTORY share-file days on round 8's
calendar.

Usage: python r30.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r8
import r10
import r19
from r3common import ROOT, Point, excess_over_market, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT30 = ROOT / "results" / "round30"
N_TESTS30 = 94  # 93 tests in rounds 1 to 29 and the fund test, 1 idea here
ALPHA30 = 0.05 / N_TESTS30
HISTORY = 250
MIN_DAYS = 200


def make_idea(ret: dict[str, np.ndarray], value: dict[str, np.ndarray], dates: np.ndarray) -> Idea10:
    """ret and value hold each symbol's daily share return and rupees traded on each of dates (round 8's calendar)."""

    def illiquidity(h: Here, sym: str, q: Point) -> float:
        r, v = ret.get(sym), value.get(sym)
        t = int(np.searchsorted(dates, h.c.days[h.t], side="right")) - 1  # the signal day, or the last before it
        if r is None or v is None or t + 1 < HISTORY:
            return math.nan
        a, b = r[t + 1 - HISTORY : t + 1], v[t + 1 - HISTORY : t + 1]
        ok = np.isfinite(a) & np.isfinite(b) & (b > 0)
        if ok.sum() < MIN_DAYS:
            return math.nan
        return float(np.mean(np.abs(a[ok]) / b[ok]) * 1e9)  # per 100 crore, for readable numbers

    return Idea10(illiquidity, grid(n=(10, 20)))


def setup30() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    ret = r19.value_by_symbol(dates, fno, "ret", "ret30_r8days.pkl")
    value = r19.value_by_symbol(dates, fno, "value", "value30_r8days.pkl")
    return c, ps, moves, {"illiquidity": make_idea(ret, value, dates)}


def check30(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10]) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    counts = [sum(1 for s in r10.scores(c, p, ideas["illiquidity"], {"n": 20}) if s in moves.ret.get(p.month, {}))
              for p in fit_ps]  # fmt: skip
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def main(stage: str) -> None:
    OUT30.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup30()
    idea = ideas["illiquidity"]
    if stage == "check":
        out = check30(c, ps, moves, ideas)
        save(OUT30 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("illiquidity", c, ps, moves, {}, ideas)
        save(OUT30 / "illiquidity_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT30 / "frozen.json", {"illiquidity": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in idea.grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, idea, q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT30 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT30 / "frozen.json").read_text())["illiquidity"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("illiquidity", rule, c, ps, moves, ideas, ALPHA30)
        save(OUT30 / "illiquidity_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
