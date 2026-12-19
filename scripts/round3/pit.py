"""The pass bar of docs/METHOD.md, used by every round from 63 on.

`judge` applies rule 4: a positive mean, more than half the calendar years up, a one-sided Newey-West p below the
bar, a block-bootstrap p below the bar, and a one-sided p below 0.05 at 1.5 times the costs.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from r3common import summarise

BLOCK = 6
DRAWS = 20000
SEED = 63


def bootstrap_p(r: np.ndarray, block: int = BLOCK, draws: int = DRAWS, seed: int = SEED) -> float:
    """One-sided p that the mean is above zero: the share of circular block bootstrap means of the demeaned series
    at or above the series' own mean (with one added to both counts)."""
    x = np.asarray(r, dtype=np.float64)
    n = len(x)
    if n < 2:
        return 1.0
    e = x - x.mean()
    rng = np.random.default_rng(seed)
    k = -(-n // block)
    starts = rng.integers(0, n, size=(draws, k))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(draws, -1)[:, :n] % n
    means = e[idx].mean(axis=1)
    return float((1 + (means >= x.mean()).sum()) / (draws + 1))


def judge(months: np.ndarray, r: np.ndarray, r_costs_15: np.ndarray, bar: float) -> dict[str, Any]:
    """Rule 4's verdict on a test, with the numbers behind it."""
    s = summarise(months, r)
    s15 = summarise(months, r_costs_15)
    boot = bootstrap_p(r)
    checks = {
        "mean_positive": bool(s["mean_month"] > 0),
        "years_up": bool(s["years_up"] * 2 > s["years"]),
        "newey_west": bool(s["p_one_sided"] < bar),
        "bootstrap": bool(boot < bar),
        "costs_x1.5": bool(s15["mean_month"] > 0 and s15["p_one_sided"] < 0.05),
    }
    return {**s, "p_bootstrap": boot, "bar": bar, "costs_x1.5": {k: s15[k] for k in ("ann_return", "p_one_sided")},
            "checks": checks, "passes": all(checks.values())}  # fmt: skip
