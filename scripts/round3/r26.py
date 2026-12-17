"""Round 26: buy the stock futures whose shares' delivery share rose most, sell those where it fell most
(docs/round26_plan.md).

Round 10's monthly long-short book of stock futures, scored by round 8's delivery score on each future's own share:
the mean delivery share over the last WINDOW trading days less the mean over the last HISTORY, counted on round 8's
calendar of NSE share files from 2007 (amendment 1), not round 10's, which starts in 2016.

Usage: python r26.py check | fit | gross | test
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

OUT26 = ROOT / "results" / "round26"
N_TESTS26 = 90  # 89 tests in rounds 1 to 25 and the fund test, 1 idea here
ALPHA26 = 0.05 / N_TESTS26
WINDOW = 20
HISTORY = 250
MIN_WINDOW = 15
MIN_HISTORY = 200


def make_idea(deliv: dict[str, np.ndarray], dates: np.ndarray) -> Idea10:
    """deliv holds each symbol's delivery share on each of dates (round 8's calendar)."""

    def delivery_rise(h: Here, sym: str, q: Point) -> float:
        d = deliv.get(sym)
        t = int(np.searchsorted(dates, h.c.days[h.t], side="right")) - 1  # the signal day, or the last before it
        lo = t + 1 - HISTORY
        if d is None or lo < 0:
            return math.nan
        recent, past = d[t + 1 - WINDOW : t + 1], d[lo : t + 1]
        a, b = recent[np.isfinite(recent)], past[np.isfinite(past)]
        if len(a) < MIN_WINDOW or len(b) < MIN_HISTORY:
            return math.nan
        return float(a.mean() - b.mean())

    return Idea10(delivery_rise, grid(n=(10, 20)))


def check26(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10]) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    idea = ideas["delivery_rise"]
    counts = [sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def setup26() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    ideas = {"delivery_rise": make_idea(r19.value_by_symbol(dates, fno, "deliv", "deliv26_r8days.pkl"), dates)}
    return c, ps, moves, ideas


def main(stage: str) -> None:
    OUT26.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup26()
    if stage == "check":
        out = check26(c, ps, moves, ideas)
        save(OUT26 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("delivery_rise", c, ps, moves, {}, ideas)
        save(OUT26 / "delivery_rise_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT26 / "frozen.json", {"delivery_rise": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["delivery_rise"].grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, ideas["delivery_rise"], q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT26 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT26 / "frozen.json").read_text())["delivery_rise"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("delivery_rise", rule, c, ps, moves, ideas, ALPHA26)
        save(OUT26 / "delivery_rise_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
