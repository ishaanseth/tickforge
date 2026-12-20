"""Round 116: physical momentum (docs/round116_plan.md), idea 203.

Round 10's long-short stock-futures book, scored at each monthly expiry by the inverse-turnover-weighted mean of six
21-day log returns (Choi 2014; Sharma, Guhathakurta and Pal, arXiv 2302.13245).

Usage: python r116.py check | fit | gross | test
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
from r19 import value_by_symbol

OUT116 = ROOT / "results" / "round116"
N_TESTS116 = 203  # 202 tests to round 115, 1 idea here
ALPHA116 = 0.05 / N_TESTS116
BLOCK, BLOCKS, MIN_DAYS = 21, 6, 15


def physical_momentum(ret: np.ndarray, value: np.ndarray) -> float:
    """ret and value: the share's daily returns and rupees traded over the BLOCK * BLOCKS days ending at t."""
    level = np.cumprod(1.0 + np.nan_to_num(ret))
    num = den = 0.0
    for b in range(BLOCKS):
        r = ret[b * BLOCK : (b + 1) * BLOCK]
        ok = np.isfinite(r)
        if int(ok.sum()) < MIN_DAYS:
            return math.nan
        v = math.log(float(np.prod(1.0 + r[ok])))
        val, lev = value[b * BLOCK : (b + 1) * BLOCK], level[b * BLOCK : (b + 1) * BLOCK]
        good = np.isfinite(val) & (val > 0)
        if not good.any():
            return math.nan
        turnover = float(np.sum(val[good] / lev[good]))
        if turnover <= 0:
            return math.nan
        num += v / turnover
        den += 1.0 / turnover
    return num / den


def make_idea(c: Ctx10, value: dict[str, np.ndarray]) -> Idea10:
    n = BLOCK * BLOCKS

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        x, val = c.cash.get(sym), value.get(sym)
        if x is None or val is None or h.t + 1 < n:
            return math.nan
        return physical_momentum(x[h.t + 1 - n : h.t + 1], val[h.t + 1 - n : h.t + 1])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    fno = {s for day in c.fut for s in day}
    idea = make_idea(c, value_by_symbol(c.days, fno))
    if stage == "test":
        frozen = OUT116 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["physical"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT116, "physical", idea, ALPHA116, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
