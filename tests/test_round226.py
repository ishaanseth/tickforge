"""Round 226: the Nifty and Bank Nifty skew premiums held together."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r226  # noqa: E402


def test_the_bar() -> None:
    assert r226.N_TESTS226 == 316
    assert abs(r226.ALPHA226 - 0.05 / 316) < 1e-12


def test_combine_halves_each_leg_beyond_its_own_market() -> None:
    n = (np.array([202001, 202002]), np.array([0.02, 0.01]), np.array([0.01, -0.02]))
    b = (np.array([202001, 202003]), np.array([0.04, -0.02]), np.array([0.02, 0.00]))
    m, x, missing = r226.combine(n, b, 1.0, 0.5)
    assert m.tolist() == [202001, 202002, 202003]
    assert np.allclose(x, [0.5 * 0.01 + 0.5 * 0.03, 0.5 * 0.03, 0.5 * -0.02])
    assert missing == 2
