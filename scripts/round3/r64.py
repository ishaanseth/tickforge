"""Round 64: realised volatility against implied volatility (docs/round64_plan.md), idea 128.

Usage: python r64.py check | fit | gross | test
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
from r10 import Here, Idea10, grid

OUT64 = ROOT / "results" / "round64"
N_TESTS64 = 128
ALPHA64 = 0.05 / N_TESTS64
MIN_SHARE = 0.8


def atm_iv(h: Here, sym: str) -> float:
    got = r10._ivs(h, sym)
    if got is None:
        return math.nan
    f, iv = got
    both = sorted({k for (k, call) in iv if call and (k, False) in iv}, key=lambda k: (abs(k - f), k))
    return 0.5 * (iv[(both[0], True)] + iv[(both[0], False)]) if both else math.nan


def realised(h: Here, sym: str, days: int) -> float:
    cash = h.c.cash.get(sym)
    if cash is None or h.t + 1 < days + 1:
        return math.nan
    r = cash[h.t + 1 - days : h.t + 1]
    r = r[np.isfinite(r)]
    return float(np.std(r, ddof=1) * math.sqrt(252)) if len(r) >= MIN_SHARE * days else math.nan


def vol_spread(h: Here, sym: str, q: dict[str, Any]) -> float:
    return realised(h, sym, int(q["days"])) - atm_iv(h, sym)


IDEA64 = Idea10(vol_spread, grid(days=(21, 63), n=(10, 20)), ("days",))


def main(stage: str) -> None:
    res = futbook.run(stage, OUT64, "vol_spread", IDEA64, ALPHA64)
    print(json.dumps({k: v for k, v in res.items() if k != "monthly"}, indent=1)[:3000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
