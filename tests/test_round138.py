"""Round 138: timing the Nifty with cross-sectional tail risk."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r138  # noqa: E402


def test_the_bar() -> None:
    assert r138.N_TESTS138 == 228
    assert abs(r138.ALPHA138 - 0.05 / 228) < 1e-12


def test_hill_estimator_of_a_power_tail() -> None:
    rng = np.random.default_rng(0)
    r = -(rng.pareto(3.0, 200_000) + 1.0) * 0.01  # left tail with index 3, so the Hill estimate is near 1/3
    assert abs(r138.hill(r) - 1 / 3) < 0.02
    assert math.isnan(r138.hill(r[:100]))


def test_readings_use_only_earlier_months_and_trade_two_days_later() -> None:
    tail = {200001 + i: (20000101 + 100 * i, float(i % 3)) for i in range(30)}
    reads = r138.readings(tail)
    assert all(math.isnan(s) for _, s in reads[:24])
    dates = np.array([20000101 + 100 * i for i in range(30)])
    w = r138.positions(dates, [(20000101, 1.0), (20000301, -1.0)], "short")
    assert math.isnan(w[1])  # read at close 0, traded at close 1, held over day 2
    assert w[2] == 1.0
    assert w[3] == 1.0
    assert w[4] == -1.0
