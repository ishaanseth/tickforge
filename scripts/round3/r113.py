"""Round 113: implied volatility against its own year (docs/round113_plan.md), idea 200.

Round 10's long-short stock-futures book, buying the shares whose at-the-money implied volatility on each monthly
expiry day is lowest within their own past 250 trading days, and selling those where it is highest.

Usage: python r113.py check | fit | gross | test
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
from r107 import load107

OUT113 = ROOT / "results" / "round113"
N_TESTS113 = 200  # 199 tests to round 112, 1 idea here
ALPHA113 = 0.05 / N_TESTS113
YEAR, MIN_VALUES = 250, 150


def iv_rank(today: float, past: list[float]) -> float:
    vals = [v for v in past if not math.isnan(v)]
    if math.isnan(today) or len(vals) < MIN_VALUES:
        return math.nan
    return sum(1 for v in vals if v < today) / len(vals)


def make_idea(c: Ctx10, ivs: dict[int, dict[str, float]]) -> Idea10:
    days = sorted(ivs)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        d = int(c.days[h.t])
        j = int(np.searchsorted(days, d, side="left"))
        if j >= len(days) or days[j] != d or j < YEAR:
            return math.nan
        past = [ivs[x].get(sym, math.nan) for x in days[j - YEAR : j]]
        return -iv_rank(ivs[d].get(sym, math.nan), past)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c, load107())
    if stage == "test":
        frozen = OUT113 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["ivrank"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT113, "ivrank", idea, ALPHA113, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
