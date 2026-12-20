"""Round 101: business-group spillovers (docs/round101_plan.md), idea 188.

Round 10's long-short stock-futures book over business-group members, scored at each monthly expiry by the average
return of a share's other group members over the last 20 F&O days, beyond the Nifty future (Cohen and Frazzini 2008).

Usage: python r101.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT
from r10 import Ctx10, Here, Idea10, grid
from r99 import MIN_MOVE_DAYS, MOVE_DAYS

OUT101 = ROOT / "results" / "round101"
N_TESTS101 = 188  # 187 tests to round 100, 1 idea here
ALPHA101 = 0.05 / N_TESTS101


def members(spec: dict[str, Any], day: int) -> dict[str, str]:
    """Symbol -> group on day yyyymmdd, with the dated joins applied."""
    out = {s: g for g, ss in spec["groups"].items() for s in ss}
    for s, joins in spec["joins"].items():
        for g, since in joins:
            if day >= since:
                out[s] = g
    return out


def excess(c: Ctx10, sym: str, t: int) -> float:
    x = c.cash.get(sym)
    if x is None or t + 1 < MOVE_DAYS:
        return math.nan
    r = x[t + 1 - MOVE_DAYS : t + 1]
    ok = np.isfinite(r)
    if int(ok.sum()) < MIN_MOVE_DAYS:
        return math.nan
    return float(np.prod(1.0 + r[ok]) - np.prod(1.0 + c.mkt[t + 1 - MOVE_DAYS : t + 1][ok]))


def make_idea(c: Ctx10, spec: dict[str, Any]) -> Idea10:
    cache: dict[int, dict[str, float]] = {}

    def day_scores(t: int) -> dict[str, float]:
        if t not in cache:
            mem = {s: g for s, g in members(spec, int(c.days[t])).items() if s in c.fut[t]}
            moves = {s: excess(c, s, t) for s in mem}
            out = {}
            for s, g in mem.items():
                peers = [v for p, v in moves.items() if p != s and mem[p] == g and math.isfinite(v)]
                if peers:
                    out[s] = float(np.mean(peers))
            cache[t] = out
        return cache[t]

    def group(h: Here, sym: str, q: dict[str, Any]) -> float:
        return day_scores(h.t).get(sym, math.nan)

    return Idea10(group, grid(n=(5, 10)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c, json.loads((OUT101 / "groups.json").read_text()))
    if stage == "check":
        ps = [p for p in r10.periods10(c) if r10.FIT10[0] <= p.month <= r10.FIT10[1]]
        counts = [len(r10.scores(c, p, idea, idea.grid[0])) for p in ps]
        chk = {"fit_periods": len(ps), "stocks_median": float(np.median(counts)), "stocks_min": int(min(counts)),
               "periods_below_20": sum(1 for n in counts if n < 20),
               "periods_below_40": sum(1 for n in counts if n < 40)}  # fmt: skip
        OUT101.mkdir(parents=True, exist_ok=True)
        (OUT101 / "data_check.json").write_text(json.dumps(chk, indent=1) + "\n")
        print(chk)
        return
    chk = json.loads((OUT101 / "data_check.json").read_text())
    n_fit = int(chk["fit_periods"])
    keep = [q for q in idea.grid if chk[f"periods_below_{4 * int(q['n'])}"] <= 0.10 * n_fit]  # plan: drop that N
    idea = Idea10(idea.score, keep)
    if stage == "test":
        frozen = OUT101 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["group"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT101, "group", idea, ALPHA101, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
