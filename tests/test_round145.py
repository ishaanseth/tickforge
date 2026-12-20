"""Round 145: drift after the price reaction to quarterly results."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r145  # noqa: E402


def test_the_bar() -> None:
    assert r145.N_TESTS145 == 235
    assert abs(r145.ALPHA145 - 0.05 / 235) < 1e-12


def test_results_dates_start_bursts() -> None:
    rows = [(20200110, 2, 0.0), (20200111, 5, 0.0), (20200301, 1, 0.0), (20200315, 1, 0.0)]
    assert r145.results_dates(rows) == [20200110, 20200301]


def test_announcement_return_spans_the_days_around_the_date() -> None:
    days = np.array([20200108, 20200109, 20200110, 20200113, 20200114])
    share = np.array([0.0, 0.01, 0.02, 0.03, 0.04])
    mkt = np.zeros(5)
    v, end = r145.announcement_return(days, share, mkt, 20200110)  # an F&O day: the day before, it and the day after
    assert math.isclose(v, 1.01 * 1.02 * 1.03 - 1)
    assert end == 3
    v, end = r145.announcement_return(days, share, mkt, 20200111)  # a Saturday: Friday and Monday
    assert math.isclose(v, 1.02 * 1.03 - 1)
    assert end == 3
