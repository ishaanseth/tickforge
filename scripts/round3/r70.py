"""Round 70: futures volume shocks and open-interest growth on stock futures, fitted on 2010 to 2020
(docs/round70_plan.md), ideas 139 and 140.

Usage: python r70.py fit | gross | test
"""

from __future__ import annotations

import bisect
import json
import math
import sys
from typing import Any

import futbook
import longfo
import r10
from r3common import ROOT
from r10 import Here, Idea10, grid
from r66 import FIT66

OUT70 = ROOT / "results" / "round70"
N_TESTS70 = 140
ALPHA70 = 0.05 / N_TESTS70
RECENT, BEFORE = 5, 50
MIN_SHARE = 0.8


def _traded(h: Here, sym: str, i: int) -> float | None:
    f = h.c.fut[i].get(sym)
    return None if f is None else float(f[:, 3].sum())


def volume_shock(h: Here, sym: str, q: dict[str, Any]) -> float:
    if h.t - RECENT - BEFORE + 1 < 0:
        return math.nan
    recent = [v for i in range(h.t - RECENT + 1, h.t + 1) if (v := _traded(h, sym, i)) is not None]
    before = [v for i in range(h.t - RECENT - BEFORE + 1, h.t - RECENT + 1) if (v := _traded(h, sym, i)) is not None]
    if len(recent) < MIN_SHARE * RECENT or len(before) < MIN_SHARE * BEFORE:
        return math.nan
    base = sum(before) / len(before)
    return (sum(recent) / len(recent)) / base if base > 0 else math.nan


def oi_growth(h: Here, sym: str, q: dict[str, Any]) -> float:
    j = bisect.bisect_left(h.c.expiries, h.t)
    if j == 0:
        return math.nan
    prev = h.c.expiries[j - 1]
    now, then = h.c.fut[h.t].get(sym), h.c.fut[prev].get(sym)
    if now is None or then is None:
        return math.nan
    a, b = float(now[:, 4].sum()), float(then[:, 4].sum())
    return a / b - 1.0 if b > 0 and a > 0 else math.nan


IDEAS70: dict[str, Idea10] = {
    "volume_shock": Idea10(volume_shock, grid(n=(10, 20))),
    "oi_growth": Idea10(oi_growth, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS70.items():
        if stage == "test" and not json.loads((OUT70 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT70 / name, name, idea, ALPHA70, c, FIT66, ps, moves)
        print(name, json.dumps({k: v for k, v in res.items() if k != "monthly"})[:1500])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
