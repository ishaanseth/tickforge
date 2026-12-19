"""Round 71: residual momentum and intermediate momentum."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r71  # noqa: E402


def _ctx(cash: np.ndarray, mkt: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.arange(n) + 20100101
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, mkt, expiries=[n - 1])


def test_residual_momentum_is_positive_for_steady_gains_beyond_the_market() -> None:
    rng = np.random.default_rng(0)
    mkt = rng.normal(0, 0.01, 300)
    up = 0.002 + mkt + rng.normal(0, 0.005, 300)
    down = -0.002 + mkt + rng.normal(0, 0.005, 300)
    assert r71.resid_momentum(r10.Here(_ctx(up, mkt), 299, 20300101), "AAA", {}) > 2
    assert r71.resid_momentum(r10.Here(_ctx(down, mkt), 299, 20300101), "AAA", {}) < -2


def test_intermediate_uses_months_12_to_7_only() -> None:
    cash = np.zeros(300)
    cash[299 - 251 : 299 - 125] = 0.001
    cash[299 - 125 :] = -0.05  # the last six months do not count
    v = r71.intermediate(r10.Here(_ctx(cash, np.zeros(300)), 299, 20300101), "AAA", {})
    assert v == pytest.approx(1.001**126 - 1)
    assert math.isnan(r71.intermediate(r10.Here(_ctx(cash, np.zeros(300)), 200, 20300101), "AAA", {}))
    assert r71.N_TESTS71 == 142
