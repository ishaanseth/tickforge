"""Round 173: momentum in a book with equal betas on both sides."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r173  # noqa: E402


def test_the_bar() -> None:
    assert r173.N_TESTS173 == 263
    assert abs(r173.ALPHA173 - 0.05 / 263) < 1e-12


def test_side_weights_balance_beta() -> None:
    wl, ws = r173.side_weights(0.8, 1.2)
    assert math.isclose(wl + ws, 2.0)
    assert math.isclose(wl * 0.8, ws * 1.2)
