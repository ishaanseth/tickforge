"""Round 192: long-term winners in stock futures (docs/round192_plan.md), idea 282.

Round 10's long-short stock-futures book, scored at each monthly expiry by the share's compounded return over the
three years before the last one (share-file days 253 to 756 before the signal); round 69's long-term reversal score
turned round. Higher is bought.

Usage: python r192.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r134
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT192 = ROOT / "results" / "round192"
N_TESTS192 = 282  # 281 tests to round 191, 1 idea here
ALPHA192 = 0.05 / N_TESTS192
LO_DAYS, HI_DAYS, MIN_SHARE = 756, 252, 0.8


def long_run(r: np.ndarray, end: int) -> float:
    """Compounded return over days end-LO_DAYS to end-HI_DAYS-1 (days 253 to 756 before the signal day end-1), with
    at least MIN_SHARE of them finite."""
    if end < LO_DAYS:
        return math.nan
    x = r[end - LO_DAYS : end - HI_DAYS]
    ok = np.isfinite(x)
    if ok.sum() < MIN_SHARE * len(x):
        return math.nan
    return float(np.prod(1.0 + x[ok]) - 1.0)


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        return long_run(r, end)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT192, "long_winners", idea, ALPHA192, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT192 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT192 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT192, "long_winners", idea, ALPHA192, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
