"""The five round-3 ideas (numbers 9 to 13 overall). Usage: ideas.py fit|test NAME|all."""

from __future__ import annotations

import itertools
import sys
from collections.abc import Callable

import numpy as np
from r3common import (
    BORROW_PER_YEAR,
    INDEX_COST,
    INDUSTRY_COST,
    MOM_HOLD_PER_MONTH,
    MOM_TRADE_COST,
    TRADING_DAYS,
    Data,
    Point,
    compound,
    hold,
    long_short,
    run,
)


def grid(**axes: list[object]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in itertools.product(*axes.values())]


# 9. Industry momentum (Moskowitz and Grinblatt 1999) -------------------------

INDMOM = grid(L=[3, 6, 12], S=[0, 1], H=[1, 3, 6], K=[5, 10])


def _monthly(ret: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Compound (days, assets) returns into the months ending at `ends`."""
    starts = np.r_[0, ends[:-1] + 1]
    return np.array([np.prod(1.0 + ret[a : b + 1], axis=0) - 1.0 for a, b in zip(starts, ends, strict=True)])


def _monthly_ind(data: Data) -> tuple[np.ndarray, np.ndarray]:
    ends = data.month_ends()
    return ends, _monthly(data.ind, ends)


def indmom(data: Data, p: Point) -> np.ndarray:
    ends, m = _monthly_ind(data)
    L, S, H, K = p["L"], p["S"], p["H"], p["K"]
    rebal, ws = [], []
    for j in range(L + S - 1, len(ends), H):
        score = compound(m, L, j - S)
        rebal.append(ends[j])
        ws.append(long_short(score, K))
    return hold(data.ind, np.array(rebal), np.array(ws), INDUSTRY_COST, BORROW_PER_YEAR)


# 10. Industry short-term reversal --------------------------------------------

INDREV = grid(F=[5, 21], R=[5, 21], K=[5, 10])


def indrev(data: Data, p: Point) -> np.ndarray:
    F, R, K = p["F"], p["R"], p["K"]
    rebal, ws = [], []
    for d in range(F - 1, len(data.dates), R):
        rebal.append(d)
        ws.append(long_short(compound(data.ind, F, d), K, reverse=True))
    return hold(data.ind, np.array(rebal), np.array(ws), INDUSTRY_COST, BORROW_PER_YEAR)


# 11. Risk-managed momentum (Barroso and Santa-Clara 2015) --------------------

RMMOM = grid(N=[21, 63, 126], target=[0.10, 0.12, 0.15])
CAP = 2.0


def rmmom(data: Data, p: Point) -> np.ndarray:
    N, target = p["N"], p["target"]
    hold_cost = p.get("hold_cost", MOM_HOLD_PER_MONTH)  # r3report.py varies it for the sensitivity check
    ends = data.month_ends()
    out = np.full(len(data.dates), np.nan)
    prev = 0.0
    for k, d in enumerate(ends):
        if d + 1 < N:
            continue
        vol = float(np.std(data.mom[d - N + 1 : d + 1], ddof=1) * np.sqrt(TRADING_DAYS))
        w = min(target / vol, CAP) if vol > 0 else 0.0
        end = ends[k + 1] + 1 if k + 1 < len(ends) else len(data.dates)
        seg = w * data.mom[d + 1 : end] - w * hold_cost / max(end - d - 1, 1)
        if len(seg):
            seg[0] -= MOM_TRADE_COST * abs(w - prev)
        out[d + 1 : end] = seg
        prev = w
    return out


# 12. Volatility-managed market (Moreira and Muir 2017) -----------------------

VMMKT = grid(N=[21, 63], mode=["var", "vol"], cap=[1.5, 2.0])
FIT_END = 19991231


def _realised(data: Data, N: int, d: int) -> float:
    return float(np.var(data.mkt_rf[d - N + 1 : d + 1], ddof=1) * TRADING_DAYS)


def vmmkt(data: Data, p: Point) -> np.ndarray:
    """Weight c / variance (or c / vol) on the market, with c fixed from the fit years only."""
    N, mode, cap = p["N"], p["mode"], p["cap"]
    ends = data.month_ends()
    ends = ends[ends + 1 >= N]
    sig = np.array([_realised(data, N, d) for d in ends])
    raw = 1.0 / sig if mode == "var" else 1.0 / np.sqrt(sig)
    # c: make the managed weight average 1 over the fit years (ex ante for the test)
    fit = data.dates[ends] <= FIT_END
    c = 1.0 / float(np.mean(raw[fit]))
    w = np.minimum(c * raw, cap)
    return hold(data.mkt_rf[:, None], ends, w[:, None], INDEX_COST)


# 13. Crash-aware residual industry momentum (my own) -------------------------

RESMOM = grid(L=[6, 12], K=[5, 10], V=[63, 126])
VOL_TARGET = 0.10
BETA_DAYS = 252


def resmom(data: Data, p: Point) -> np.ndarray:
    """Rank industries on return net of market beta, then size the book to a 10% vol target.

    Industry momentum loads on the market after a fall and crashes in the
    rebound (Daniel and Moskowitz 2016). Ranking on the part of each
    industry's return that the market does not explain removes that loading,
    and sizing the whole book by its own recent volatility cuts exposure when
    momentum is most dangerous.
    """
    L, K, V = p["L"], p["K"], p["V"]
    ends, m = _monthly_ind(data)
    mm = _monthly(data.mkt_rf[:, None], ends)
    rebal, ws = [], []
    for j in range(L, len(ends)):
        d_form = ends[j - 1]  # formation ends one month before the decision (skip a month)
        if d_form + 1 < BETA_DAYS or ends[j] + 1 < V:
            continue
        x = data.mkt_rf[d_form - BETA_DAYS + 1 : d_form + 1]
        y = data.ind[d_form - BETA_DAYS + 1 : d_form + 1]
        ok = np.all(np.isfinite(y), axis=0)
        beta = np.full(y.shape[1], np.nan)
        xc = x - x.mean()
        beta[ok] = (xc @ (y[:, ok] - y[:, ok].mean(axis=0))) / (xc @ xc)
        resid = compound(m, L, j - 1) - beta * compound(mm, L, j - 1)
        w = long_short(resid, K)
        past = np.nan_to_num(data.ind[ends[j] - V + 1 : ends[j] + 1]) @ w
        vol = float(np.std(past, ddof=1) * np.sqrt(TRADING_DAYS))
        scale = min(VOL_TARGET / vol, 2.0) if vol > 0 else 0.0
        rebal.append(ends[j])
        ws.append(w * scale)
    return hold(data.ind, np.array(rebal), np.array(ws), INDUSTRY_COST, BORROW_PER_YEAR)


Fn = Callable[[Data, Point], np.ndarray]

IDEAS = {
    "indmom": (INDMOM, indmom, False),
    "indrev": (INDREV, indrev, False),
    "rmmom": (RMMOM, rmmom, False),
    "vmmkt": (VMMKT, vmmkt, True),
    "resmom": (RESMOM, resmom, False),
}

if __name__ == "__main__":
    stage, which = sys.argv[1], sys.argv[2]
    for name in IDEAS if which == "all" else [which]:
        g, f, vs = IDEAS[name]
        run(name, stage, g, f, vs)
