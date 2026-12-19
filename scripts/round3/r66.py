"""Round 66: momentum, lottery stocks and the 52-week high on stock futures, fitted on 2010 to 2020
(docs/round66_plan.md), ideas 130 to 132.

Usage: python r66.py check | fit | gross | test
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
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid
from r15 import lottery
from r52 import momentum

OUT66 = ROOT / "results" / "round66"
N_TESTS66 = 132
ALPHA66 = 0.05 / N_TESTS66
FIT66 = (201002, 202012)
HIGH_DAYS = 252
MIN_SHARE = 0.8
_LEVEL: dict[tuple[int, str], tuple[Ctx10, np.ndarray]] = {}  # keeps the context alive, so its id is not reused


def near_high(h: Here, sym: str, q: dict[str, Any]) -> float:
    """The share's price over its highest in the last 252 trading days, from its daily returns (80% present)."""
    cash = h.c.cash.get(sym)
    if cash is None or h.t + 1 < HIGH_DAYS:
        return math.nan
    window = cash[h.t + 1 - HIGH_DAYS : h.t + 1]
    if np.isfinite(window).sum() < MIN_SHARE * HIGH_DAYS:
        return math.nan
    key = (id(h.c), sym)
    if key not in _LEVEL:
        _LEVEL[key] = (h.c, np.cumprod(1.0 + np.nan_to_num(cash)))
    lv = _LEVEL[key][1][h.t + 1 - HIGH_DAYS : h.t + 1]
    return float(lv[-1] / lv.max())


IDEAS66: dict[str, Idea10] = {
    "momentum": Idea10(momentum, grid(n=(10, 20))),
    "lottery": Idea10(lottery, grid(n=(10, 20))),
    "near_high": Idea10(near_high, grid(n=(10, 20))),
}


def check(c: Ctx10) -> dict[str, Any]:
    years = c.days // 10000
    out: dict[str, Any] = {}
    ok = True
    for y in np.unique(years).tolist():
        idx = np.flatnonzero(years == y)
        exp = sum(1 for i in c.expiries if years[i] == y)
        med = float(np.median([len(c.fut[i]) for i in idx]))
        out[str(y)] = {"days": len(idx), "expiries": exp, "stock_futures_median": med}
        ok &= exp > 0 and med >= 100
    out["passes"] = bool(ok)
    return out


def main(stage: str) -> None:
    c = longfo.load_long()
    if stage == "check":
        res = check(c)
        OUT66.mkdir(parents=True, exist_ok=True)
        save(OUT66 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS66.items():
        res = futbook.run(stage, OUT66 / name, name, idea, ALPHA66, c, FIT66, ps, moves) if stage != "test" or \
            json.loads((OUT66 / name / "frozen.json").read_text())[name] else {"skipped": "nothing frozen"}  # fmt: skip
        print(name, json.dumps({k: v for k, v in res.items() if k != "monthly"})[:1500])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
