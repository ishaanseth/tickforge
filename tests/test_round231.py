"""Round 231: Wikipedia views of Indian companies before Nifty moves."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r231  # noqa: E402


def test_the_bar() -> None:
    assert r231.N_TESTS231 == 321
    assert abs(r231.ALPHA231 - 0.05 / 321) < 1e-12


def test_week_ends_and_windows() -> None:
    ends = r231.week_ends(np.array([20200106, 20200107, 20200110, 20200113, 20200116]))
    assert ends == [20200110, 20200116]
    tot = {20200103 + k: 10 for k in range(7)}  # 3 to 9 January
    n = r231.weekly_views(tot, [20200110, 20200116])
    assert n[20200110] == 70.0  # the 7 UTC days before 10 January, not the 10th itself
    assert math.isnan(n[20200116])


def test_readings_sell_after_a_rise() -> None:
    n = {1: 10.0, 2: 10.0, 3: 10.0, 4: 12.0, 5: 9.0}
    assert r231.readings(n, 3)[3:] == [(4, -1.0), (5, 1.0)]
    assert all(math.isnan(v) for _, v in r231.readings(n, 3)[:3])
