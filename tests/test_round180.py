"""Round 180: timing the Nifty with its overnight returns."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r180  # noqa: E402


def test_the_bar() -> None:
    assert r180.N_TESTS180 == 270
    assert abs(r180.ALPHA180 - 0.05 / 270) < 1e-12


def test_overnight_sum() -> None:
    opens, prev = np.full(20, 101.0), np.full(20, 100.0)
    assert math.isclose(r180.overnight_sum(opens, prev), -20 * math.log(1.01))
    assert math.isnan(r180.overnight_sum(opens[:10], prev[:10]))
