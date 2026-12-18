"""Round 41: buy the stock futures dearest against their share, sell the cheapest (docs/round41_plan.md).

Round 10's monthly long-short book of stock futures, scored by the log of the period contract's price over its own
share's close on the signal day, from round 8's share files matched by symbol.

Usage: python r41.py check | fit | gross | test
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
from r3common import ROOT, Point, excess_over_market, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, contract, grid, price

OUT41 = ROOT / "results" / "round41"
N_TESTS41 = 105  # 104 tests in rounds 1 to 40 and the fund test, 1 idea here
ALPHA41 = 0.05 / N_TESTS41
MAX_BASIS = 0.05  # a score beyond this either way is a mismatch and is dropped
MIN_FOUND = 0.95
MAX_DROPPED = 0.02

Closes = dict[int, dict[str, float]]  # day index -> symbol -> share close


def share_closes(c: Ctx10, ps: list[Period10]) -> Closes:
    """Each signal day's share closes from round 8's share file, by symbol, in the EQ, BE or BZ series."""
    out: Closes = {}
    for p in ps:
        rows = r8.read_cm(int(c.days[p.signal]))
        day: dict[str, float] = {}
        for r in rows or []:
            if r.series in r8.SERIES and r.close > 0:
                day.setdefault(r.symbol, r.close)
        out[p.signal] = day
    return out


def raw_basis(c: Ctx10, closes: Closes, t: int, expiry: int, sym: str) -> float:
    """log(future / share) on day index t for the contract nearest expiry; NaN if either price is missing."""
    f = price(contract(c.fut[t].get(sym), expiry))
    s = closes.get(t, {}).get(sym, math.nan)
    if not (math.isfinite(f) and math.isfinite(s) and f > 0 and s > 0):
        return math.nan
    return math.log(f / s)


def make_idea(closes: Closes) -> Idea10:
    def basis(h: Here, sym: str, q: Point) -> float:
        b = raw_basis(h.c, closes, h.t, h.expiry, sym)
        return b if math.isfinite(b) and abs(b) <= MAX_BASIS else math.nan

    return Idea10(basis, grid(n=(10, 20)))


def setup41() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    return c, ps, moves, {"basis": make_idea(share_closes(c, ps))}


def check41(c: Ctx10, ps: list[Period10], moves: Moves, closes: Closes, idea: Idea10) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    universe = found = dropped = 0
    counts = []
    for p in fit_ps:
        held = moves.ret.get(p.month, {})
        for sym in held:
            universe += 1
            b = raw_basis(c, closes, p.signal, p.expiry, sym)
            if math.isfinite(b):
                found += 1
                dropped += abs(b) > MAX_BASIS
        counts.append(sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in held))
    found_share = found / max(universe, 1)
    dropped_share = dropped / max(found, 1)
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {
        "fit_periods": len(fit_ps),
        "universe": universe,
        "found": found,
        "found_share": found_share,
        "dropped": dropped,
        "dropped_share": dropped_share,
        "median_stocks": float(np.median(counts)) if counts else 0.0,
        "min_stocks": int(min(counts)) if counts else 0,
        "share_below_80": short,
        "passes_plan_check": bool(found_share >= MIN_FOUND and dropped_share <= MAX_DROPPED),
        "n20_allowed": bool(short <= MAX_SKIP_FIT),
    }


def main(stage: str) -> None:
    OUT41.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup41()
    idea = ideas["basis"]
    if stage == "check":
        closes = share_closes(c, ps)
        out = check41(c, ps, moves, closes, idea)
        save(OUT41 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        check = json.loads((OUT41 / "data_check.json").read_text())
        if not check["passes_plan_check"]:
            raise SystemExit("the data check failed")
        if not check["n20_allowed"]:
            idea.grid = [q for q in idea.grid if q["n"] != 20]
        res = r10.fit10("basis", c, ps, moves, {}, ideas)
        save(OUT41 / "basis_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT41 / "frozen.json", {"basis": frozen})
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
        save(OUT41 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT41 / "frozen.json").read_text())["basis"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("basis", rule, c, ps, moves, ideas, ALPHA41)
        save(OUT41 / "basis_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
