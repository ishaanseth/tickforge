"""Round 82: price delay and erratic trading (docs/round82_plan.md), ideas 162 and 163.

Round 10's long-short stock-futures book from 2010, scored at each monthly expiry by how much lagged market returns
explain a stock future's daily returns (162, highest bought) or how erratic its share's daily trading is (163, lowest
bought).

Usage: python r82.py check | fit | gross | test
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
import r78
from r3common import ROOT
from r10 import Here, Idea10, grid
from r71 import FIT71

OUT82 = ROOT / "results" / "round82"
N_TESTS82 = 163  # 161 tests to round 81, 2 ideas here
ALPHA82 = 0.05 / N_TESTS82
WINDOW = 250
MIN_OBS = 150
LAGS = 4


def r2(y: np.ndarray, x: np.ndarray) -> float:
    """R squared of y on x with an intercept."""
    a = np.column_stack([np.ones(len(y)), x])
    coef, *_ = np.linalg.lstsq(a, y, rcond=None)
    e = y - a @ coef
    tss = float(((y - y.mean()) ** 2).sum())
    return 1.0 - float((e**2).sum()) / tss if tss > 0 else math.nan


def delay(ret: np.ndarray, mkt: np.ndarray, t: int) -> float:
    """1 - R2(market today) / R2(market today and 4 lags), over the WINDOW days to t."""
    lo = t + 1 - WINDOW
    if lo < LAGS:
        return math.nan
    y = ret[lo : t + 1]
    lags = np.column_stack([mkt[lo - k : t + 1 - k] for k in range(LAGS + 1)])
    ok = np.isfinite(y)
    if ok.sum() < MIN_OBS:
        return math.nan
    full = r2(y[ok], lags[ok])
    if not full > 0:
        return math.nan
    return 1.0 - r2(y[ok], lags[ok, :1]) / full


def make_ideas(p: r78.Panel, share_value: dict[str, np.ndarray], dates: np.ndarray) -> dict[str, Idea10]:
    col = {s: k for k, s in enumerate(p.syms)}

    def price_delay(h: Here, sym: str, q: dict[str, Any]) -> float:
        k = col.get(sym)
        return math.nan if k is None else delay(p.ret[:, k], p.mkt, h.t)

    def steady(h: Here, sym: str, q: dict[str, Any]) -> float:
        sv = share_value.get(sym)
        if sv is None:
            return math.nan
        hi = int(np.searchsorted(dates, h.c.days[h.t], side="right"))
        a = sv[max(0, hi - WINDOW) : hi].astype(np.float64)
        a = a[np.isfinite(a) & (a > 0)]
        if len(a) < MIN_OBS:
            return math.nan
        return -float(a.std() / a.mean())

    return {"delay": Idea10(price_delay, grid(n=(10, 20))), "steady": Idea10(steady, grid(n=(10, 20)))}


def main(stage: str) -> None:
    c = longfo.load_long()
    p = r78.panel(c)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    value = r19.value_by_symbol(dates, fno, "value", "value81_long.pkl")
    ideas = make_ideas(p, value, dates)
    ps = r10.periods10(c)
    moves = None if stage == "check" else r10.stock_moves(c, ps)
    for name, idea in ideas.items():
        out = OUT82 / name
        if stage == "test":
            fz = out / "frozen.json"
            if not fz.exists() or not json.loads(fz.read_text())[name]:
                print(name, "nothing frozen")
                continue
        res = futbook.run(stage, out, name, idea, ALPHA82, c, FIT71, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:2500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
