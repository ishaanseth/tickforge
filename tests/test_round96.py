"""Round 96: attention on Wikipedia."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r96  # noqa: E402


def test_the_bar() -> None:
    assert r96.N_TESTS96 == 182
    assert abs(r96.ALPHA96 - 0.05 / 182) < 1e-12


def test_windows_end_the_day_before() -> None:
    v = np.arange(100, dtype=float)  # day i has i views, day 0 is 1 April 2016
    w = r96.window(v, 20160411, 3)  # 11 April is day 10; days 7, 8, 9
    assert w is not None
    assert w.tolist() == [7.0, 8.0, 9.0]
    assert r96.window(v, 20160403, 7) is None


def test_scores() -> None:
    v = np.full(200, 10.0)
    v[100:107] = 100.0  # a shock on days 100 to 106; 10 July 2016 is day 100
    assert abs(r96.shock_score(v, 20160710)) < 1e-12  # not yet seen on the expiry day
    s = r96.shock_score(v, 20160717)  # the last 7 whole days are the shock
    assert math.isclose(s, math.log1p(100.0) - math.log1p(10.0))
    assert math.isnan(r96.shock_score(np.zeros(200), 20160717))
    assert math.isclose(r96.neglect_score(v, 20160710), -math.log1p(10.0))
