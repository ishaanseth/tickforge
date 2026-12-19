"""Round 68: the put-call ratio and frog in the pan on stock futures, fitted on 2010 to 2020 (docs/round68_plan.md),
ideas 135 and 136.

Usage: python r68.py fit | gross | test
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
from r10 import Here, Idea10, grid, pcr
from r15 import past
from r52 import SKIP, WINDOW
from r66 import FIT66

OUT68 = ROOT / "results" / "round68"
N_TESTS68 = 136
ALPHA68 = 0.05 / N_TESTS68
MIN_SHARE = 0.8


def frog(h: Here, sym: str, q: dict[str, Any]) -> float:
    """PRET × (−ID) over the WINDOW days ending SKIP days before the signal."""
    r = past(h.c, sym, h.t - SKIP, WINDOW)
    if r is None or h.t - SKIP < 0:
        return math.nan
    r = r[np.isfinite(r)]
    if len(r) < MIN_SHARE * WINDOW:
        return math.nan
    pret = float(np.prod(1.0 + r) - 1.0)
    ident = math.copysign(1.0, pret) * (float((r < 0).mean()) - float((r > 0).mean()))
    return pret * -ident


IDEAS68: dict[str, Idea10] = {
    "pcr": Idea10(pcr, grid(side=("low",), n=(10, 20)), ("side",)),
    "frog": Idea10(frog, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS68.items():
        if stage == "test" and not json.loads((OUT68 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT68 / name, name, idea, ALPHA68, c, FIT66, ps, moves)
        print(name, json.dumps({k: v for k, v in res.items() if k != "monthly"})[:1500])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
