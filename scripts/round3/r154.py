"""Round 154: the busy month a year ago (docs/round154_plan.md), idea 244.

Round 10's long-short stock-futures book, scored at each monthly expiry by 12 times the share of the last 252
share-file days' rupees traded that fell in their first 21 days, the weeks that line up a year back with the coming
holding month (after Frazzini and Lamont 2007). Higher is bought.

Usage: python r154.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r132
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT154 = ROOT / "results" / "round154"
N_TESTS154 = 244  # 243 tests to round 153, 1 idea here
ALPHA154 = 0.05 / N_TESTS154
YEAR, MONTH, MIN_MONTH, MIN_YEAR = 252, 21, 15, 200


def busy_share(v: np.ndarray) -> float:
    """v: the last YEAR days' rupees traded, oldest first. 12 x the first MONTH days' share of the year's total."""
    if len(v) < YEAR:
        return math.nan
    a = v[:MONTH]
    if np.isfinite(a).sum() < MIN_MONTH or np.isfinite(v).sum() < MIN_YEAR:
        return math.nan
    total = float(np.nansum(v))
    return 12.0 * float(np.nansum(a)) / total if total > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    tdays, trades = r132.load_trades({s for day in c.fut for s in day})

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        tv = trades.get(sym)
        if tv is None:
            return math.nan
        end = int(np.searchsorted(tdays, int(c.days[h.t]), side="right"))
        if end < YEAR:
            return math.nan
        return busy_share(tv[end - YEAR : end, 0])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT154, "busy month", idea, ALPHA154, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT154 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT154 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT154, "busy month", idea, ALPHA154, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
