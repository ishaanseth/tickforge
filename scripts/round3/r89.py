"""Round 89: last fortnight's winners, held for a month (docs/round89_plan.md), idea 173.

Round 10's long-short stock-futures book from 2010, scored at each monthly expiry by the last 10 F&O days' return;
the highest are bought. Chosen from round 78's fit years, so its fit is a formality.

Usage: python r89.py fit | gross | test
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
import r78
from r3common import ROOT
from r10 import Here, Idea10, grid
from r66 import FIT66

OUT89 = ROOT / "results" / "round89"
N_TESTS89 = 173  # 172 tests to round 88, 1 idea here
ALPHA89 = 0.05 / N_TESTS89
DAYS = 10


def make_idea(p: r78.Panel) -> Idea10:
    col = {s: k for k, s in enumerate(p.syms)}

    def fortnight(h: Here, sym: str, q: dict[str, Any]) -> float:
        k = col.get(sym)
        if k is None or h.t + 1 < DAYS:
            return math.nan
        w = p.ret[h.t + 1 - DAYS : h.t + 1, k]
        return float(w.sum()) if np.isfinite(w).all() else math.nan

    return Idea10(fortnight, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    idea = make_idea(r78.panel(c))
    if stage == "test" and not json.loads((OUT89 / "frozen.json").read_text())["fortnight"]:
        print("nothing frozen")
        return
    res = futbook.run(stage, OUT89, "fortnight", idea, ALPHA89, c, FIT66, ps, None)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
