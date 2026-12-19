"""Round 92: futures open interest against share trading (docs/round92_plan.md), idea 176.

Round 10's long-short stock-futures book from 2010, scored at each monthly expiry by the rupee value of futures open
interest over the share's average daily rupees traded; the lowest are bought.

Usage: python r92.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import longfo
import numpy as np
import r8
import r10
import r19
from r3common import ROOT
from r10 import Here, Idea10, contract, grid, price
from r66 import FIT66

OUT92 = ROOT / "results" / "round92"
N_TESTS92 = 176  # 175 tests to round 91, 1 idea here
ALPHA92 = 0.05 / N_TESTS92
WINDOW = 20
MIN_SHARE_DAYS = 15


def make_idea(share_value: dict[str, np.ndarray], dates: np.ndarray) -> Idea10:
    def uncrowded(h: Here, sym: str, q: dict[str, Any]) -> float:
        rows = h.c.fut[h.t].get(sym)
        sv = share_value.get(sym)
        if rows is None or sv is None:
            return math.nan
        px = price(contract(rows, h.expiry))
        oi = float(np.nansum(rows[:, 4]))
        hi = int(np.searchsorted(dates, h.c.days[h.t], side="right"))
        a = sv[max(0, hi - WINDOW) : hi].astype(np.float64)
        a = a[np.isfinite(a) & (a > 0)]
        if not (math.isfinite(px) and oi > 0) or len(a) < MIN_SHARE_DAYS:
            return math.nan
        return -math.log(oi * px / float(a.mean()))

    return Idea10(uncrowded, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    idea = make_idea(r19.value_by_symbol(dates, fno, "value", "value81_long.pkl"), dates)
    if stage == "test" and not json.loads((OUT92 / "frozen.json").read_text())["uncrowded"]:
        print("nothing frozen")
        return
    res = futbook.run(stage, OUT92, "uncrowded", idea, ALPHA92, c, FIT66, ps, None)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
