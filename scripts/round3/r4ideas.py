"""Round 4's four ideas (docs/round4_plan.md) on Europe, Japan and Asia Pacific ex Japan.

python r4ideas.py fit all    # score every grid point on 1990-2006, write *_fit.json
python r4ideas.py test all   # run the frozen rules once on 2007 onwards
"""

from __future__ import annotations

import sys
from itertools import product

import numpy as np
from r3common import Point, compound
from r4common import (
    FACTOR_HOLD_PER_MONTH,
    FACTOR_TRADE_COST,
    FACTORS,
    FUTURES_COST,
    TRADED,
    Data4,
    Evaluate4,
    hold4,
    load4,
    run4,
    vol_scale,
)

NF = len(TRADED) * len(FACTORS)
FAC_TRADE = np.full(NF, FACTOR_TRADE_COST)
FAC_HOLD = np.tile([FACTOR_HOLD_PER_MONTH[f] for f in FACTORS], len(TRADED))
WML = [i * len(FACTORS) + FACTORS.index("WML") for i in range(len(TRADED))]
FACMOM_VOL_DAYS = 63


def grid(**axes: list[object]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


def monthly_matrix(daily: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Compound each column of a daily matrix into the months that end at rows `ends`."""
    starts = np.r_[0, ends[:-1] + 1]
    return np.array([np.prod(1.0 + daily[a : b + 1], axis=0) - 1.0 for a, b in zip(starts, ends, strict=True)])


def tsmom(data: Data4, p: Point) -> np.ndarray:
    """15. Each region's market, long or short by the sign of its past L months, at 10% volatility."""
    L, N = p["L"], p["N"]
    ends = data.month_ends()
    mm = monthly_matrix(data.mkt, ends)
    nr = data.mkt.shape[1]
    rebal, ws = [], []
    for j in range(L - 1, len(ends)):
        d = int(ends[j])
        if d + 1 < N:
            continue
        sig = np.nan_to_num(np.sign(compound(mm, L, j)))
        w = np.array([sig[i] * vol_scale(np.nan_to_num(data.mkt[d - N + 1 : d + 1, i])) for i in range(nr)]) / nr
        rebal.append(d)
        ws.append(w)
    return hold4(data.mkt, np.array(rebal), np.array(ws), np.full(nr, FUTURES_COST), np.zeros(nr))


def facmom(data: Data4, p: Point) -> np.ndarray:
    """16. Each of 15 factors held by the sign of its past L months, the book sized to 10% volatility."""
    L, mode = p["L"], p["mode"]
    ends = data.month_ends()
    mf = monthly_matrix(data.fac, ends)
    rebal, ws = [], []
    for j in range(L - 1, len(ends)):
        d = int(ends[j])
        if d + 1 < FACMOM_VOL_DAYS:
            continue
        c = compound(mf, L, j)
        raw = np.where(c > 0, 1.0, -1.0 if mode == "ls" else 0.0)
        raw[~np.isfinite(c)] = 0.0
        raw /= NF
        past = np.nan_to_num(data.fac[d - FACMOM_VOL_DAYS + 1 : d + 1]) @ raw
        rebal.append(d)
        ws.append(raw * vol_scale(past))
    return hold4(data.fac, np.array(rebal), np.array(ws), FAC_TRADE, FAC_HOLD)


def gated(data: Data4, p: Point) -> np.ndarray:
    """17. Each region's momentum factor, held only after its market rose over the past G months."""
    G, N = p["G"], p["N"]
    ends = data.month_ends()
    mm = monthly_matrix(data.mkt, ends)
    nr = len(TRADED)
    rebal, ws = [], []
    for j in range(G - 1, len(ends)):
        d = int(ends[j])
        if d + 1 < N:
            continue
        up = compound(mm, G, j) > 0
        w = np.zeros(NF)
        for i in range(nr):
            if up[i]:
                w[WML[i]] = vol_scale(np.nan_to_num(data.fac[d - N + 1 : d + 1, WML[i]])) / nr
        rebal.append(d)
        ws.append(w)
    return hold4(data.fac, np.array(rebal), np.array(ws), FAC_TRADE, FAC_HOLD)


def usled(data: Data4, p: Point) -> np.ndarray:
    """18. Each factor abroad held by the sign of the same North American factor over the past L days.

    The signal ends the day before the decision day: each region closes before the
    US on the same date, so a US return from day d is not known at the region's close.
    """
    L, R = p["L"], p["R"]
    n = len(data.dates)
    rebal, ws = [], []
    for d in range(L, n, R):
        sig = np.nan_to_num(np.sign(np.prod(1.0 + data.na[d - L : d], axis=0) - 1.0))
        rebal.append(d)
        ws.append(np.tile(sig, len(TRADED)) / NF)
    return hold4(data.fac, np.array(rebal), np.array(ws), FAC_TRADE, FAC_HOLD)


IDEAS: dict[str, tuple[list[Point], Evaluate4, bool]] = {
    "tsmom": (grid(L=[3, 6, 12], N=[21, 63]), tsmom, True),
    "facmom": (grid(L=[1, 6, 12], mode=["ls", "long"]), facmom, False),
    "gated": (grid(G=[12, 24, 36], N=[63, 126]), gated, False),
    "usled": (grid(L=[5, 21, 63], R=[5, 21]), usled, False),
}

if __name__ == "__main__":
    stage, which = sys.argv[1], sys.argv[2]
    data = load4()
    for name in IDEAS if which == "all" else [which]:
        g, fn, vs_market = IDEAS[name]
        run4(name, stage, g, fn, vs_market, data)
