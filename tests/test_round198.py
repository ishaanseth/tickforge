"""Round 198: timing the Nifty with market breadth."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r198  # noqa: E402


def test_the_bar() -> None:
    assert r198.N_TESTS198 == 288
    assert abs(r198.ALPHA198 - 0.05 / 288) < 1e-12


def test_breadth() -> None:
    ret = np.array([0.01, 0.02, -0.01, 0.0, np.nan, 0.03])
    value = np.array([1e7, 1e7, 1e7, 1e7, 1e7, 1e3])
    r198.MIN_SHARE_DAYS = 2
    try:
        assert math.isclose(r198.breadth(ret, value), (2 - 1) / 3)
    finally:
        r198.MIN_SHARE_DAYS = 10_000
    assert math.isnan(r198.breadth(ret, value))
