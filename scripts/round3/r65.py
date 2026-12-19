"""Round 65: idiosyncratic volatility in stock futures (docs/round65_plan.md), idea 129.

Usage: python r65.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
from r3common import ROOT
from r10 import Here, Idea10, grid

OUT65 = ROOT / "results" / "round65"
N_TESTS65 = 129
ALPHA65 = 0.05 / N_TESTS65
MIN_SHARE = 0.8


def idio_vol(h: Here, sym: str, days: int) -> float:
    cash = h.c.cash.get(sym)
    if cash is None or h.t + 1 < days + 1:
        return math.nan
    y = cash[h.t + 1 - days : h.t + 1]
    x = h.c.mkt[h.t + 1 - days : h.t + 1]
    ok = np.isfinite(y) & np.isfinite(x)
    if ok.sum() < MIN_SHARE * days:
        return math.nan
    y, x = y[ok], x[ok]
    xc = x - x.mean()
    b = float(xc @ (y - y.mean()) / (xc @ xc)) if xc @ xc > 0 else 0.0
    e = y - y.mean() - b * xc
    return float(np.std(e, ddof=2))


def calm(h: Here, sym: str, q: dict[str, Any]) -> float:
    return -idio_vol(h, sym, int(q["days"]))


IDEA65 = Idea10(calm, grid(days=(21, 63), n=(10, 20)), ("days",))


def main(stage: str) -> None:
    res = futbook.run(stage, OUT65, "idio_vol", IDEA65, ALPHA65)
    print(json.dumps({k: v for k, v in res.items() if k != "monthly"}, indent=1)[:3000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
