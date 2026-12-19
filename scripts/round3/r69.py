"""Round 69: same-month seasonality and long-term reversal on stock futures, fitted on 2013 to 2020
(docs/round69_plan.md), ideas 137 and 138.

Usage: python r69.py fit | gross | test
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

OUT69 = ROOT / "results" / "round69"
N_TESTS69 = 138
ALPHA69 = 0.05 / N_TESTS69
FIT69 = (201302, 202012)
MIN_SHARE = 0.8
YEARS, MIN_YEARS = 5, 3
_MONTHS: dict[int, tuple[np.ndarray, dict[int, np.ndarray]]] = {}  # keeps the array alive, so its id is not reused


def month_index(days: np.ndarray) -> dict[int, np.ndarray]:
    """yyyymm -> indices of the context's days in that month."""
    key = id(days)
    if key not in _MONTHS:
        ym = days // 100
        _MONTHS[key] = (days, {int(m): np.flatnonzero(ym == m) for m in np.unique(ym)})
    return _MONTHS[key][1]


def seasonal(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    if cash is None:
        return math.nan
    target = h.expiry // 100
    now = int(h.c.days[h.t]) // 100
    months = month_index(h.c.days)
    got = []
    for k in range(1, YEARS + 1):
        m = target - 100 * k
        idx = months.get(m)
        if idx is None or m >= now or idx[-1] > h.t:
            continue
        r = cash[idx]
        if np.isfinite(r).sum() >= MIN_SHARE * len(idx):
            got.append(float(np.prod(1.0 + r[np.isfinite(r)]) - 1.0))
    return float(np.mean(got)) if len(got) >= MIN_YEARS else math.nan


def long_reversal(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    lo, hi = h.t - 755, h.t - 252
    if cash is None or lo < 1:
        return math.nan
    r = cash[lo : hi + 1]
    ok = np.isfinite(r)
    if ok.sum() < MIN_SHARE * len(r):
        return math.nan
    return -float(np.prod(1.0 + r[ok]) - 1.0)


IDEAS69: dict[str, Idea10] = {
    "seasonal": Idea10(seasonal, grid(n=(10, 20))),
    "long_reversal": Idea10(long_reversal, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS69.items():
        if stage == "test" and not json.loads((OUT69 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT69 / name, name, idea, ALPHA69, c, FIT69, ps, moves)
        print(name, json.dumps({k: v for k, v in res.items() if k != "monthly"})[:1500])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
