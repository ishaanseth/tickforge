"""Round 176: timing the Nifty with market turnover."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r176  # noqa: E402


def test_the_bar() -> None:
    assert r176.N_TESTS176 == 266
    assert abs(r176.ALPHA176 - 0.05 / 266) < 1e-12


def test_turnover_counts_eq_shares_only() -> None:
    value = np.full((20, 3), 5.0)
    eq = np.array([[True, True, False]] * 20)
    assert math.isclose(r176.turnover(value, eq), -10.0)
    assert math.isnan(r176.turnover(value[:10], eq[:10]))
