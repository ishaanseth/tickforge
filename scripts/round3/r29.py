"""Round 29: buy the stock futures rolled over most above their usual, or the reverse (docs/round29_plan.md).

Round 10's monthly long-short book of stock futures. A stock's rollover on an expiry day is its open interest in
contracts expiring after that day over its open interest in all its contracts; the score is that less the mean of its
rollovers on the HISTORY expiry days before.

Usage: python r29.py check | fit | gross | test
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

OUT29 = ROOT / "results" / "round29"
N_TESTS29 = 93  # 92 tests in rounds 1 to 28 and the fund test, 1 idea here
ALPHA29 = 0.05 / N_TESTS29
HISTORY = 3


def rollover(c: Ctx10, t: int, sym: str) -> float:
    """Open interest beyond day t's contracts expiring that day, over all; NaN without positive open interest."""
    fut = c.fut[t].get(sym)
    if fut is None or not len(fut):
        return math.nan
    total = float(fut[:, 4].sum())
    if not total > 0:
        return math.nan
    return float(fut[fut[:, 0] > c.days[t], 4].sum()) / total


def rollover_rise(h: Here, sym: str, q: Point) -> float:
    k = h.c.expiries.index(h.t) if h.t in h.c.expiries else -1
    if k < HISTORY:
        return math.nan
    now = rollover(h.c, h.t, sym)
    past = [rollover(h.c, t, sym) for t in h.c.expiries[k - HISTORY : k]]
    if not math.isfinite(now) or not all(math.isfinite(x) for x in past):
        return math.nan
    v = now - float(np.mean(past))
    return v if q["side"] == "high" else -v


IDEA29 = Idea10(rollover_rise, grid(side=("high", "low"), n=(10, 20)), ("side",))


def check29(c: Ctx10, ps: list[Period10], moves: Moves) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    q = {"side": "high", "n": 20}
    counts = [sum(1 for s in r10.scores(c, p, IDEA29, q) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def main(stage: str) -> None:
    OUT29.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    ideas = {"rollover": IDEA29}
    if stage == "check":
        out = check29(c, ps, moves)
        save(OUT29 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("rollover", c, ps, moves, {}, ideas)
        save(OUT29 / "rollover_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["side", "n"], "side": fz["side"], "n": fz["n"],
                                           "beta": fz["beta"], "sharpe": fz["sharpe"], "t_nw": fz["t_nw"],
                                           "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT29 / "frozen.json", {"rollover": frozen})
        for r in res["grid"]:
            print(r["side"], r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in IDEA29.grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, IDEA29, q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT29 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT29 / "frozen.json").read_text())["rollover"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("rollover", rule, c, ps, moves, ideas, ALPHA29)
        save(OUT29 / "rollover_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
