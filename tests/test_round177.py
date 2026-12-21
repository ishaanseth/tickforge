"""Round 177: timing the Nifty with average skewness."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r177  # noqa: E402


def test_the_bar() -> None:
    assert r177.N_TESTS177 == 267
    assert abs(r177.ALPHA177 - 0.05 / 267) < 1e-12


def test_average_skewness() -> None:
    r = np.zeros((20, 600))
    r[:, :] = -0.001
    r[0, :] = 0.019  # one jump up for every share: positive skewness
    v = np.full((20, 600), 2e6)
    assert r177.average_skewness(r, v) > 3
    assert math.isnan(r177.average_skewness(-r[:, :100], v[:, :100]))
