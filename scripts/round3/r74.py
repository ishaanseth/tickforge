"""Round 74: price acceleration and return skewness on stock futures, fitted on 2011 to 2020
(docs/round74_plan.md), ideas 146 and 147.

Usage: python r74.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import longfo
import numpy as np
import r10
from r3common import ROOT
from r10 import Here, Idea10, grid
from r71 import FIT71

OUT74 = ROOT / "results" / "round74"
N_TESTS74 = 147
ALPHA74 = 0.05 / N_TESTS74
MIN_SHARE = 0.8


def _compound(cash: np.ndarray, lo: int, hi: int) -> float:
    r = cash[lo : hi + 1]
    ok = np.isfinite(r)
    if ok.sum() < MIN_SHARE * len(r):
        return math.nan
    return float(np.prod(1.0 + r[ok]) - 1.0)


def acceleration(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    if cash is None or h.t - 251 < 1:
        return math.nan
    return _compound(cash, h.t - 125, h.t) - _compound(cash, h.t - 251, h.t - 126)


def low_skew(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    if cash is None or h.t - 251 < 1:
        return math.nan
    r = cash[h.t - 251 : h.t + 1]
    r = r[np.isfinite(r)]
    if len(r) < MIN_SHARE * 252:
        return math.nan
    e = r - r.mean()
    s = float(np.sqrt((e**2).mean()))
    return -float((e**3).mean()) / s**3 if s > 0 else math.nan


IDEAS74: dict[str, Idea10] = {
    "acceleration": Idea10(acceleration, grid(n=(10, 20))),
    "low_skew": Idea10(low_skew, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS74.items():
        if stage == "test" and not json.loads((OUT74 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT74 / name, name, idea, ALPHA74, c, FIT71, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:1500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
