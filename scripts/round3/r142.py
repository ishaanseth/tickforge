"""Round 142: option-active stock futures in the week after expiry (docs/round142_plan.md), idea 232.

At each monthly expiry E, stocks with the most option open interest (later expiries) against futures open interest
(later expiries) are bought and the least sold from the close of E + 1 to the close of E + 6 (Hess 1982).

Usage: python r142.py check | fit | gross | test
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

OUT142 = ROOT / "results" / "round142"
N_TESTS142 = 232  # 231 tests to round 141, 1 idea here
ALPHA142 = 0.05 / N_TESTS142
HOLD = 5


def weeks_after(c: Ctx10) -> list[Period10]:
    out = []
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        if a + 1 + HOLD < b:
            e = int(c.days[b])
            out.append(Period10(a, a + 1, a + 1 + HOLD, e, e // 100))
    return out


def activity_after(opt: dict[tuple[int, bool], float] | None, fut: np.ndarray | None, day: int) -> float:
    """Option over futures open interest, counting only contracts expiring after `day`; NaN unless both positive."""
    if opt is None or fut is None or not len(fut):
        return math.nan
    o = sum(v for (e, _), v in opt.items() if e > day)
    f = float(fut[fut[:, 0] > day, 4].sum())
    return o / f if o > 0 and f > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    oi = r136.load_oi()

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        d = int(c.days[h.t])
        return activity_after(oi.get(d, {}).get(sym), c.fut[h.t].get(sym), d)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    ps = weeks_after(c)
    if stage == "check":
        res = futbook.run("check", OUT142, "after_expiry", idea, ALPHA142, c, ps=ps)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT142 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT142 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT142, "after_expiry", idea, ALPHA142, c, ps=ps, moves=r10.stock_moves(c, ps))
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
