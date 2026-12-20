"""Round 140: option-active stock futures in the expiry week (docs/round140_plan.md), idea 230.

Each month, the stocks with the most option open interest against their futures open interest, read 6 F&O days
before the monthly expiry, are bought and the least sold from the next close to the expiry close (Stivers and Sun
2013), on round 10's daily futures and costs.

Usage: python r140.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r136
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, Period10, grid

OUT140 = ROOT / "results" / "round140"
N_TESTS140 = 230  # 229 tests to round 139, 1 idea here
ALPHA140 = 0.05 / N_TESTS140
LEAD = 6  # the signal is read this many F&O days before the expiry


def expiry_weeks(c: Ctx10) -> list[Period10]:
    out = []
    for e in c.expiries:
        if e - LEAD >= 0:
            d = int(c.days[e])
            out.append(Period10(e - LEAD, e - LEAD + 1, e, d, d // 100))
    return out


def activity(opt: dict[tuple[int, bool], float] | None, fut: np.ndarray | None) -> float:
    """Total option open interest over total futures open interest; NaN unless both are positive."""
    if opt is None or fut is None or not len(fut):
        return math.nan
    o, f = sum(opt.values()), float(fut[:, 4].sum())
    return o / f if o > 0 and f > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    oi = r136.load_oi()

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        return activity(oi.get(int(c.days[h.t]), {}).get(sym), c.fut[h.t].get(sym))

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    ps = expiry_weeks(c)
    if stage == "check":
        res = futbook.run("check", OUT140, "expiry_week", idea, ALPHA140, c, ps=ps)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT140 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT140 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT140, "expiry_week", idea, ALPHA140, c, ps=ps, moves=r10.stock_moves(c, ps))
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
