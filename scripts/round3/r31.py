"""Round 31: buy the stock futures nearest their 52-week high, sell those furthest below it (docs/round31_plan.md).

Round 10's monthly long-short book of stock futures, scored as in George and Hwang (2004): each future's own share's
price on the signal day over its highest price in the last HISTORY share-file days on round 8's calendar, built from
the daily returns.

Usage: python r31.py check | fit | gross | test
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

OUT31 = ROOT / "results" / "round31"
N_TESTS31 = 95  # 94 tests in rounds 1 to 30 and the fund test, 1 idea here
ALPHA31 = 0.05 / N_TESTS31
HISTORY = 250
MIN_DAYS = 200


def make_idea(ret: dict[str, np.ndarray], dates: np.ndarray) -> Idea10:
    """ret holds each symbol's daily share return on each of dates (round 8's calendar), NaN with no trade."""

    def near_high(h: Here, sym: str, q: Point) -> float:
        r = ret.get(sym)
        t = int(np.searchsorted(dates, h.c.days[h.t], side="right")) - 1  # the signal day, or the last before it
        if r is None or t + 1 < HISTORY:
            return math.nan
        a = r[t + 1 - HISTORY : t + 1].astype(np.float64)
        ok = np.isfinite(a)
        if ok.sum() < MIN_DAYS:
            return math.nan
        index = np.cumprod(1.0 + np.where(ok, a, 0.0))  # a day with no return is no move
        return float(index[-1] / index.max())

    return Idea10(near_high, grid(n=(10, 20)))


def setup31() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    ret = r19.value_by_symbol(dates, fno, "ret", "ret30_r8days.pkl")  # round 30's cache of the same returns
    return c, ps, moves, {"near_high": make_idea(ret, dates)}


def check31(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10]) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    counts = [sum(1 for s in r10.scores(c, p, ideas["near_high"], {"n": 20}) if s in moves.ret.get(p.month, {}))
              for p in fit_ps]  # fmt: skip
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def main(stage: str) -> None:
    OUT31.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup31()
    idea = ideas["near_high"]
    if stage == "check":
        out = check31(c, ps, moves, ideas)
        save(OUT31 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("near_high", c, ps, moves, {}, ideas)
        save(OUT31 / "near_high_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT31 / "frozen.json", {"near_high": frozen})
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
        save(OUT31 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT31 / "frozen.json").read_text())["near_high"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("near_high", rule, c, ps, moves, ideas, ALPHA31)
        save(OUT31 / "near_high_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
