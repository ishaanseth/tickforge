"""Round 134: reversal among drifting shares."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r134  # noqa: E402


def test_the_bar() -> None:
    assert r134.N_TESTS134 == 224
    assert abs(r134.ALPHA134 - 0.05 / 224) < 1e-12


def test_only_drifting_shares_are_scored_by_minus_last_months_return() -> None:
    up = np.r_[np.full(42, 0.01), np.full(21, -0.001)]  # 42 of 63 days up: 67%
    assert math.isclose(r134.drift_reversal(up), -((1 - 0.001) ** 21 - 1))
    flat = np.r_[np.full(30, 0.01), np.full(33, -0.01)]  # 48% up
    assert math.isnan(r134.drift_reversal(flat))
