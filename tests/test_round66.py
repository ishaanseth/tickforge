"""Round 66: classic signals on the long fit."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r66  # noqa: E402


def _ctx(cash: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.array([20100101 + i for i in range(n)])
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, np.zeros(n), expiries=[n - 1])


def test_near_high_is_one_at_a_new_high_and_below_after_a_fall() -> None:
    up = np.r_[np.nan, np.full(299, 0.001)]
    c = _ctx(up)
    assert r66.near_high(r10.Here(c, 299, 20300101), "AAA", {}) == pytest.approx(1.0)
    down = up.copy()
    down[-1] = -0.10
    c2 = _ctx(down)
    assert r66.near_high(r10.Here(c2, 299, 20300101), "AAA", {}) == pytest.approx(0.9)


def test_near_high_needs_a_year_and_the_bar() -> None:
    c = _ctx(np.full(100, 0.001))
    assert math.isnan(r66.near_high(r10.Here(c, 99, 20300101), "AAA", {}))
    assert r66.N_TESTS66 == 132
    assert r66.FIT66[0] < 201601
