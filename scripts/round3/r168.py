"""Round 168: return kurtosis (docs/round168_plan.md), idea 258.

Round 10's long-short stock-futures book, scored at each monthly expiry by the kurtosis of the share's daily returns
over the last 63 share-file days (after Amaya, Christoffersen, Jacobs and Vasquez 2015). Higher is bought.

Usage: python r168.py check | fit | gross | test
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

OUT168 = ROOT / "results" / "round168"
N_TESTS168 = 258  # 257 tests to round 167, 1 idea here
ALPHA168 = 0.05 / N_TESTS168
WIN, MIN_VALID = 63, 50


def kurtosis(r: np.ndarray) -> float:
    """Sample kurtosis of the finite values; NaN with under MIN_VALID of them or no variance."""
    x = r[np.isfinite(r)]
    if len(x) < MIN_VALID:
        return math.nan
    d = x - x.mean()
    v = float(np.mean(d**2))
    return float(np.mean(d**4)) / v**2 if v > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        return kurtosis(r[end - WIN : end]) if end >= WIN else math.nan

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT168, "kurtosis", idea, ALPHA168, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT168 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT168 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT168, "kurtosis", idea, ALPHA168, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
