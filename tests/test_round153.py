"""Round 153: timing the Nifty with the 52-week and record highs."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r153  # noqa: E402


def test_the_bar() -> None:
    assert r153.N_TESTS153 == 243
    assert abs(r153.ALPHA153 - 0.05 / 243) < 1e-12


def test_anchor_score() -> None:
    c = np.r_[np.full(300, 200.0), np.full(300, 100.0)]  # a record at 200, a year flat at 100
    assert math.isclose(r153.anchor_score(c), 1.0 - 0.5)
    assert math.isclose(r153.anchor_score(np.linspace(1, 2, 400)), 0.0)  # at a record
    assert math.isnan(r153.anchor_score(np.ones(100)))
