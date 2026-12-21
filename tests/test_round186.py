"""Round 186: round 185's locked upper closes with a 5-purchase data check."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r186  # noqa: E402


def test_the_bar() -> None:
    assert r186.N_TESTS186 == 276
    assert abs(r186.ALPHA186 - 0.05 / 276) < 1e-12
    assert r186.MIN_PURCHASES == 5


def test_book_is_zero_without_positions_and_charges_costs() -> None:
    n = 6
    d: dict[str, np.ndarray] = {"days": np.arange(n), "ret": np.full((n, 1), 0.01, np.float32)}
    out = r186.book(d, [(0, 1, 3)], np.zeros(n), np.zeros(0, np.int64), 0.0)
    assert np.isnan(out[:2]).all()
    assert np.allclose(out[2:4], 0.01)
    assert np.allclose(out[4:], 0.0)
    costly = r186.book(d, [(0, 1, 3)], np.zeros(n), np.zeros(0, np.int64), 1.0)
    assert costly[2] < out[2]
    assert costly[3] < out[3]
