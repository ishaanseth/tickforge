"""Round 189: timing the Nifty with the market's share of locked upper closes."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r189  # noqa: E402


def test_the_bar() -> None:
    assert r189.N_TESTS189 == 279
    assert abs(r189.ALPHA189 - 0.05 / 279) < 1e-12


def test_readings_calm_at_or_below_the_median() -> None:
    vals = {200000 + m: (20000000 + m, 0.01) for m in range(1, 25)}
    vals[200025] = (20000025, 0.01)
    vals[200026] = (20000026, 0.02)
    reads = dict(r189.readings189(vals))
    assert math.isnan(reads[20000001])
    assert reads[20000025] == 1.0
    assert reads[20000026] == -1.0
