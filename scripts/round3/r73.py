"""Round 73: basis momentum in stock futures, fitted on 2011 to 2020 (docs/round73_plan.md), idea 145.

Usage: python r73.py fit | gross | test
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
from r10 import MAX_FUT_MOVE, Ctx10, Here, Idea10, grid, price
from r71 import FIT71

OUT73 = ROOT / "results" / "round73"
N_TESTS73 = 145
ALPHA73 = 0.05 / N_TESTS73
DAYS = 252
MIN_SHARE = 0.8
_DAILY: dict[tuple[int, str], tuple[Ctx10, np.ndarray]] = {}  # keeps the context alive, so its id is not reused


def _row(fut: np.ndarray | None, expiry: float) -> np.ndarray | None:
    if fut is None:
        return None
    m = fut[fut[:, 0] == expiry]
    return m[0] if len(m) else None


def spread_returns(c: Ctx10, sym: str) -> np.ndarray:
    """For each day, the near contract's return less the next one's (contracts fixed as of the day before); NaN
    where either is missing or moved beyond 20%."""
    key = (id(c), sym)
    if key in _DAILY:
        return _DAILY[key][1]
    out = np.full(len(c.days), np.nan)
    for i in range(1, len(c.days)):
        prev = c.fut[i - 1].get(sym)
        if prev is None:
            continue
        live = prev[prev[:, 0] > c.days[i - 1]]
        if len(live) < 2:
            continue
        rs = []
        for e in (live[0, 0], live[1, 0]):
            a, b = price(_row(prev, e)), price(_row(c.fut[i].get(sym), e))
            r = b / a - 1.0 if math.isfinite(a) and math.isfinite(b) else math.nan
            rs.append(r if math.isfinite(r) and abs(r) <= MAX_FUT_MOVE else math.nan)
        out[i] = rs[0] - rs[1]
    _DAILY[key] = (c, out)
    return out


def _compound_pair(c: Ctx10, sym: str, lo: int, hi: int) -> float:
    s = spread_returns(c, sym)[lo : hi + 1]
    ok = np.isfinite(s)
    if ok.sum() < MIN_SHARE * (hi - lo + 1):
        return math.nan
    return float(s[ok].sum())


def basis_momentum(h: Here, sym: str, q: dict[str, Any]) -> float:
    lo = h.t - DAYS + 1
    if lo < 1:
        return math.nan
    return _compound_pair(h.c, sym, lo, h.t)


IDEA73 = Idea10(basis_momentum, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    if stage == "test" and not json.loads((OUT73 / "frozen.json").read_text())["basis_momentum"]:
        print("nothing frozen")
        return
    res = futbook.run(stage, OUT73, "basis_momentum", IDEA73, ALPHA73, c, FIT71, ps, moves)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:2500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
