"""Round 75: futures churn and news-day drift."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r75  # noqa: E402


def _ctx(traded: list[float], oi: list[float], cash: np.ndarray) -> r10.Ctx10:
    n = len(traded)
    days = np.arange(n) + 20100101
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, traded[i], oi[i]]])} for i in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, np.zeros(n), expiries=[n - 1])


def test_churn_is_trading_over_open_interest() -> None:
    c = _ctx([10.0] * 30, [100.0] * 30, np.zeros(30))
    assert r75.low_churn(r10.Here(c, 29, 20300101), "AAA", {}) == pytest.approx(-210 / 100)


def test_news_drift_sums_returns_on_heavy_days_only_and_the_bar() -> None:
    traded = [10.0] * 71 + [10.0] * 10 + [50.0] + [10.0] * 9
    cash = np.full(91, 0.01)
    cash[81] = 0.05
    c = _ctx(traded, [100.0] * 91, cash)
    assert r75.news_drift(r10.Here(c, 90, 20300101), "AAA", {}) == pytest.approx(0.05)
    quiet = _ctx([10.0] * 91, [100.0] * 91, cash)
    assert math.isnan(r75.news_drift(r10.Here(quiet, 90, 20300101), "AAA", {}))
    assert r75.N_TESTS75 == 149
