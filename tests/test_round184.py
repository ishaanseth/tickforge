"""Round 184: buying the tax year's biggest losers."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r184  # noqa: E402


def test_the_bar() -> None:
    assert r184.N_TESTS184 == 274
    assert abs(r184.ALPHA184 - 0.05 / 274) < 1e-12


def test_picks_take_the_biggest_losers() -> None:
    x = np.array([0.1, -0.5, np.nan, -0.2, 0.3, -0.1])
    picks = r184.picks184({7: x}, 2)
    assert picks[7].tolist() == [1, 3]
    assert r184.picks184({7: x}, 3) == {}
