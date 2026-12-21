"""Round 158: the trend in trading activity."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r158  # noqa: E402


def test_the_bar() -> None:
    assert r158.N_TESTS158 == 248
    assert abs(r158.ALPHA158 - 0.05 / 248) < 1e-12


def test_activity_trend() -> None:
    n = np.full(252, 100.0)
    assert math.isclose(r158.activity_trend(n), 0.0, abs_tol=1e-12)
    n[-63:] = 200.0
    assert r158.activity_trend(n) > 0
    n[-30:] = np.nan
    assert math.isnan(r158.activity_trend(n))
