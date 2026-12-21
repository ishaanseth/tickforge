"""Round 178: timing the Nifty with average stock variance."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r178  # noqa: E402


def test_the_bar() -> None:
    assert r178.N_TESTS178 == 268
    assert abs(r178.ALPHA178 - 0.05 / 268) < 1e-12


def test_average_variance() -> None:
    r = np.tile(np.array([0.01, -0.01]), (600, 10)).T
    v = np.full(r.shape, 2e6)
    assert math.isclose(r178.average_variance(r, v), 1e-4)
    assert math.isnan(r178.average_variance(r[:, :100], v[:, :100]))
