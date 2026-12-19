"""Round 72: downside beta and coskewness on stock futures, fitted on 2011 to 2020 (docs/round72_plan.md), ideas
143 and 144.

Usage: python r72.py fit | gross | test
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

OUT72 = ROOT / "results" / "round72"
N_TESTS72 = 144
ALPHA72 = 0.05 / N_TESTS72
DAYS = 252
MIN_SHARE = 0.8


def _window(h: Here, sym: str) -> tuple[np.ndarray, np.ndarray] | None:
    cash = h.c.cash.get(sym)
    lo = h.t - DAYS + 1
    if cash is None or lo < 1:
        return None
    y, x = cash[lo : h.t + 1], h.c.mkt[lo : h.t + 1]
    ok = np.isfinite(y) & np.isfinite(x)
    if ok.sum() < MIN_SHARE * DAYS:
        return None
    return y[ok], x[ok]


def downside_beta(h: Here, sym: str, q: dict[str, Any]) -> float:
    w = _window(h, sym)
    if w is None:
        return math.nan
    y, x = w
    down = x < x.mean()
    if down.sum() < 20:
        return math.nan
    yd, xd = y[down], x[down]
    xc = xd - xd.mean()
    return float(xc @ (yd - yd.mean()) / (xc @ xc)) if xc @ xc > 0 else math.nan


def coskew(h: Here, sym: str, q: dict[str, Any]) -> float:
    w = _window(h, sym)
    if w is None:
        return math.nan
    y, x = w
    ei, em = y - y.mean(), x - x.mean()
    den = float(np.sqrt((ei**2).mean()) * (em**2).mean())
    return -float((ei * em**2).mean()) / den if den > 0 else math.nan


IDEAS72: dict[str, Idea10] = {
    "downside_beta": Idea10(downside_beta, grid(n=(10, 20))),
    "coskew": Idea10(coskew, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS72.items():
        if stage == "test" and not json.loads((OUT72 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT72 / name, name, idea, ALPHA72, c, FIT71, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:1500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
