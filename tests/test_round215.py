"""Round 215: timing the Nifty with the copper-to-gold ratio."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r215  # noqa: E402


def test_the_bar() -> None:
    assert r215.N_TESTS215 == 305
    assert abs(r215.ALPHA215 - 0.05 / 305) < 1e-12


def test_readings_compare_three_months_back() -> None:
    vals = {1: (11, 1.0), 2: (12, 9.0), 3: (13, 9.0), 4: (14, 1.5), 5: (15, 8.0), 6: (16, math.nan)}
    reads = r215.readings215(vals)
    assert all(math.isnan(s) for _, s in reads[:3])
    assert reads[3] == (14, 1.0)  # 1.5 against 1.0
    assert reads[4] == (15, -1.0)  # 8.0 against 9.0
    assert math.isnan(reads[5][1])
