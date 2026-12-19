"""Round 87: rollover and build-up in each stock future (docs/round87_plan.md), ideas 170 and 171.

Round 10's long-short stock-futures book from 2010, scored at each monthly expiry by the next-month share of open
interest the day before (170), or the month's open-interest growth (171), each signed by the month's price change.

Usage: python r87.py check | fit | gross | test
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
from r10 import Ctx10, Here, Idea10, grid, price

OUT87 = ROOT / "results" / "round87"
N_TESTS87 = 171  # 169 tests to round 86, 2 ideas here
ALPHA87 = 0.05 / N_TESTS87
FIT87 = (201003, 202012)
MAX_MOVE = 0.40


def _row(rows: np.ndarray | None, exp: float) -> np.ndarray | None:
    if rows is None:
        return None
    m = rows[rows[:, 0] == exp]
    return m[0] if len(m) else None


def prev_expiry(c: Ctx10, t: int) -> int | None:
    k = [e for e in c.expiries if e < t]
    return k[-1] if k else None


def month_change(c: Ctx10, sym: str, a: int, b: int, exp: float) -> float:
    """The contract expiring at `exp`: price change from day a's close to day b's, NaN beyond MAX_MOVE."""
    p0, p1 = price(_row(c.fut[a].get(sym), exp)), price(_row(c.fut[b].get(sym), exp))
    r = p1 / p0 - 1.0 if math.isfinite(p0) and math.isfinite(p1) else math.nan
    return r if math.isfinite(r) and abs(r) <= MAX_MOVE else math.nan


def signed_rollover(h: Here, sym: str, q: dict[str, Any]) -> float:
    c, t = h.c, h.t
    a = prev_expiry(c, t)
    if a is None or t < 1:
        return math.nan
    rows = c.fut[t - 1].get(sym)
    if rows is None:
        return math.nan
    e = float(c.days[t])
    near, nxt = _row(rows, e), rows[rows[:, 0] > e]
    if near is None or not len(nxt) or not (near[4] + nxt[0, 4]) > 0:
        return math.nan
    share = float(nxt[0, 4] / (near[4] + nxt[0, 4]))
    r = month_change(c, sym, a, t - 1, e)
    return share * float(np.sign(r)) if math.isfinite(r) else math.nan


def signed_buildup(h: Here, sym: str, q: dict[str, Any]) -> float:
    c, t = h.c, h.t
    a = prev_expiry(c, t)
    if a is None:
        return math.nan
    r0, r1 = c.fut[a].get(sym), c.fut[t].get(sym)
    if r0 is None or r1 is None:
        return math.nan
    oi0, oi1 = float(np.nansum(r0[:, 4])), float(np.nansum(r1[:, 4]))
    if not (oi0 > 0 and oi1 > 0):
        return math.nan
    r = month_change(c, sym, a, t, float(c.days[t]))
    if not math.isfinite(r):
        return math.nan
    return max(math.log(oi1 / oi0), 0.0) * float(np.sign(r))


IDEAS87 = {"rollover": Idea10(signed_rollover, grid(n=(10, 20))), "buildup": Idea10(signed_buildup, grid(n=(10, 20)))}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = None if stage == "check" else r10.stock_moves(c, ps)
    for name, idea in IDEAS87.items():
        out = OUT87 / name
        if stage == "test":
            fz = out / "frozen.json"
            if not fz.exists() or not json.loads(fz.read_text())[name]:
                print(name, "nothing frozen")
                continue
        res = futbook.run(stage, out, name, idea, ALPHA87, c, FIT87, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:2500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
