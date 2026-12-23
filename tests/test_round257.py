"""Round 257: Connors RSI(2) and Supertrend on every stock future."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r257  # noqa: E402


def test_the_bar() -> None:
    assert r257.N_TESTS257 == 354


def test_book_lags_two_days_and_splits_capital() -> None:
    pos = np.array([[1.0, -1.0], [1.0, -1.0], [1.0, -1.0], [1.0, -1.0]])
    traded = np.ones((4, 2), dtype=bool)
    fret = np.array([[0.5, 0.5], [0.5, 0.5], [0.02, 0.01], [0.04, -0.02]])
    r = r257.book(pos, traded, fret, gross=True)
    assert list(r[:2]) == [0.0, 0.0]
    assert abs(r[2] - (0.02 - 0.01) / 2) < 1e-12
    assert abs(r[3] - (0.04 + 0.02) / 2) < 1e-12


def test_supertrend_on_a_rising_series_is_long() -> None:
    c = np.linspace(100, 200, 60)[:, None]
    p = r257.supertrend_positions(c + 1, c - 1, c)
    assert p[-1, 0] == 1.0
    assert p[5, 0] == 0.0
