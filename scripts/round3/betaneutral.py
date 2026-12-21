"""Rank a stock-futures score against beta: each period, the residual of a cross-sectional regression of the score on
each stock's 252-day beta to the Nifty (round 167 on)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from r10 import Ctx10, Here, Idea10

BETA_DAYS, MIN_BETA_DAYS = 252, 200


def slope(r: np.ndarray, m: np.ndarray) -> float:
    """The slope of r on m with a constant; NaN with under MIN_BETA_DAYS usable days."""
    ok = np.isfinite(r) & np.isfinite(m)
    if ok.sum() < MIN_BETA_DAYS:
        return math.nan
    x, y = m[ok] - m[ok].mean(), r[ok] - r[ok].mean()
    vx = float(x @ x)
    return float(x @ y) / vx if vx > 0 else math.nan


def residualise(raw: dict[str, float], beta: dict[str, float]) -> dict[str, float]:
    """The residuals of raw on (1, beta) over the stocks with both finite."""
    keys = [k for k in raw if math.isfinite(raw[k]) and math.isfinite(beta.get(k, math.nan))]
    if len(keys) < 3:
        return {}
    y = np.array([raw[k] for k in keys])
    x = np.column_stack([np.ones(len(keys)), np.array([beta[k] for k in keys])])
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    return dict(zip(keys, (y - x @ coef).tolist(), strict=True))


def wrap(c: Ctx10, base: Idea10, dates: np.ndarray, cash: dict[str, np.ndarray], mkt: np.ndarray) -> Idea10:
    """base's score ranked against beta, with share returns on `dates` and the Nifty's daily return `mkt`."""
    cache: dict[int, dict[str, float]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        if h.t not in cache:
            end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
            raw, beta = {}, {}
            for s in sorted(c.fut[h.t]):
                raw[s] = base.score(h, s, q)
                r = cash.get(s)
                if r is not None and end >= BETA_DAYS:
                    beta[s] = slope(r[end - BETA_DAYS : end], mkt[end - BETA_DAYS : end])
            cache[h.t] = residualise(raw, beta)
        return cache[h.t].get(sym, math.nan)

    return Idea10(score, base.grid)
