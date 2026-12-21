"""Round 200: the quarter's losers in the first week of the next quarter."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r200  # noqa: E402


def test_the_bar() -> None:
    assert r200.N_TESTS200 == 290
    assert abs(r200.ALPHA200 - 0.05 / 290) < 1e-12
    assert r200.HOLD == 5


def test_picks_take_the_quarter_losers() -> None:
    x = np.array([0.1, -0.5, np.nan, -0.2, 0.3, -0.1])
    assert r200.picks200({7: x}, 2)[7].tolist() == [1, 3]
