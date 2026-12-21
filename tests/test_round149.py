"""Round 149: closes below the day's midpoint."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r149  # noqa: E402


def test_the_bar() -> None:
    assert r149.N_TESTS149 == 239
    assert abs(r149.ALPHA149 - 0.05 / 239) < 1e-12


def test_mid_gap() -> None:
    assert math.isclose(r149.mid_gap(110.0, 90.0, 100.0), 0.0, abs_tol=1e-12)
    assert r149.mid_gap(110.0, 90.0, 95.0) > 0 > r149.mid_gap(110.0, 90.0, 108.0)
    assert math.isnan(r149.mid_gap(110.0, 90.0, 111.0))


def test_window_needs_valid_days() -> None:
    x = np.full(21, 0.01)
    assert math.isclose(r149.window_score(x), 0.01)
    x[:7] = np.nan
    assert math.isnan(r149.window_score(x))
