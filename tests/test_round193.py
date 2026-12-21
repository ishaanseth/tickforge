"""Round 193: timing the Nifty with fear abroad, the US VIX."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r193  # noqa: E402


def test_the_bar() -> None:
    assert r193.N_TESTS193 == 283
    assert abs(r193.ALPHA193 - 0.05 / 283) < 1e-12


def test_readings_fearful_above_the_median() -> None:
    vals = {200000 + m: (20000000 + m, 15.0) for m in range(1, 25)}
    vals[200025] = (20000025, 15.0)
    vals[200026] = (20000026, 30.0)
    reads = dict(r193.readings193(vals))
    assert math.isnan(reads[20000001])
    assert reads[20000025] == -1.0
    assert reads[20000026] == 1.0


def test_gap_days_crosses_months() -> None:
    assert r193.gap_days(20100129, 20100201) == 3
