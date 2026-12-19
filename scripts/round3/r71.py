"""Round 71: residual momentum and intermediate momentum on stock futures, fitted on 2011 to 2020
(docs/round71_plan.md), ideas 141 and 142.

Usage: python r71.py fit | gross | test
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

OUT71 = ROOT / "results" / "round71"
N_TESTS71 = 142
ALPHA71 = 0.05 / N_TESTS71
FIT71 = (201102, 202012)
MIN_SHARE = 0.8
WINDOW, SKIP = 231, 21


def resid_momentum(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    hi = h.t - SKIP
    lo = hi - WINDOW + 1
    if cash is None or lo < 1:
        return math.nan
    y, x = cash[lo : hi + 1], h.c.mkt[lo : hi + 1]
    ok = np.isfinite(y) & np.isfinite(x)
    if ok.sum() < MIN_SHARE * WINDOW:
        return math.nan
    y, x = y[ok], x[ok]
    xc = x - x.mean()
    b = float(xc @ (y - y.mean()) / (xc @ xc)) if xc @ xc > 0 else 0.0
    e = y - y.mean() - b * xc + (y.mean() - b * x.mean())  # residual including the share's own drift
    s = float(np.std(e, ddof=2))
    return float(e.sum() / s) if s > 0 else math.nan


def intermediate(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    lo, hi = h.t - 251, h.t - 126
    if cash is None or lo < 1:
        return math.nan
    r = cash[lo : hi + 1]
    ok = np.isfinite(r)
    if ok.sum() < MIN_SHARE * len(r):
        return math.nan
    return float(np.prod(1.0 + r[ok]) - 1.0)


IDEAS71: dict[str, Idea10] = {
    "resid_momentum": Idea10(resid_momentum, grid(n=(10, 20))),
    "intermediate": Idea10(intermediate, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS71.items():
        if stage == "test" and not json.loads((OUT71 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT71 / name, name, idea, ALPHA71, c, FIT71, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:1500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
