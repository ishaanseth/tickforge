"""Round 102: the slope of stock option volatility."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r102  # noqa: E402


def test_the_bar() -> None:
    assert r102.N_TESTS102 == 189
    assert abs(r102.ALPHA102 - 0.05 / 189) < 1e-12


def test_layout() -> None:
    o = np.array([[100.0, 1.0, 5.0, 3.0, 40.0]])
    got = r102.as12(o)
    assert got is not None
    assert got.tolist() == [[100.0, 1.0, 5.0, 0.0, 3.0, 40.0]]
    assert r102.as12(None) is None
