"""Round 69: same-month seasonality and long-term reversal."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r69  # noqa: E402


def _ctx(days: np.ndarray, cash: np.ndarray) -> r10.Ctx10:
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, 5.0, 5.0]])} for _ in days]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, np.zeros(len(days)), expiries=[len(days) - 1])


def test_seasonal_averages_the_same_month_in_past_years() -> None:
    days = np.array([y * 10000 + m * 100 + d for y in range(2010, 2014) for m in range(1, 13) for d in (5, 15)])
    cash = np.where((days // 100) % 100 == 3, 0.01, 0.0)
    c = _ctx(days, cash)
    t = int(np.flatnonzero(days == 20130215)[0])
    v = r69.seasonal(r10.Here(c, t, 20130328), "AAA", {})
    assert v == pytest.approx(1.01**2 - 1)
    assert math.isnan(r69.seasonal(r10.Here(c, 10, 20100428), "AAA", {}))


def test_long_reversal_needs_three_years_and_the_bar() -> None:
    days = np.arange(800) + 20100101
    c = _ctx(days, np.full(800, 0.001))
    assert r69.long_reversal(r10.Here(c, 799, 20300101), "AAA", {}) == pytest.approx(-(1.001**504 - 1))
    assert math.isnan(r69.long_reversal(r10.Here(c, 500, 20300101), "AAA", {}))
    assert r69.N_TESTS69 == 138
