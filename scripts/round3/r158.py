"""Round 158: the trend in trading activity (docs/round158_plan.md), idea 248.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus ln(mean daily trades over the last
63 share-file days / mean over the last 252), after Haugen and Baker (1996). Higher is bought.

Usage: python r158.py check | fit | gross | test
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

OUT158 = ROOT / "results" / "round158"
N_TESTS158 = 248  # 247 tests to round 157, 1 idea here
ALPHA158 = 0.05 / N_TESTS158
SHORT, LONG, MIN_SHORT, MIN_LONG = 63, 252, 50, 200


def activity_trend(n: np.ndarray) -> float:
    """n: the last LONG days' trade counts, oldest first. ln(mean of the last SHORT / mean of all)."""
    if len(n) < LONG:
        return math.nan
    s = n[-SHORT:]
    if np.isfinite(s).sum() < MIN_SHORT or np.isfinite(n).sum() < MIN_LONG:
        return math.nan
    a, b = float(np.nanmean(s)), float(np.nanmean(n))
    return math.log(a / b) if a > 0 and b > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    tdays, trades = r132.load_trades({s for day in c.fut for s in day})

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        tv = trades.get(sym)
        if tv is None:
            return math.nan
        end = int(np.searchsorted(tdays, int(c.days[h.t]), side="right"))
        if end < LONG:
            return math.nan
        x = activity_trend(tv[end - LONG : end, 1])
        return -x if math.isfinite(x) else math.nan

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT158, "activity trend", idea, ALPHA158, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT158 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT158 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT158, "activity trend", idea, ALPHA158, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
