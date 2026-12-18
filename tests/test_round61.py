"""Round 61: the month's winners on the day before the monthly expiry."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r61  # noqa: E402


def test_compounded_needs_every_day() -> None:
    r = np.array([np.nan, 0.1, 0.1, np.nan, 0.0])
    assert r61.compounded(r, 1, 2) == pytest.approx(0.21)
    assert math.isnan(r61.compounded(r, 1, 3))
    assert math.isnan(r61.compounded(None, 1, 2))


def test_last_move_follows_round_10s_rule() -> None:
    assert r61.last_move(100.0, 101.0, 0.012) == pytest.approx(0.01)
    assert r61.last_move(100.0, 50.0, 0.01) == pytest.approx(0.01)  # a split: the share's return is used
    assert math.isnan(r61.last_move(100.0, 130.0, math.nan))
    assert r61.last_move(100.0, 105.0, math.nan) == pytest.approx(0.05)


def test_book_buys_winners() -> None:
    syms = [f"S{i:02d}" for i in range(8)]
    m = r61.Month61(202101, {s: float(i) for i, s in enumerate(syms)}, {s: 0.01 * i for i, s in enumerate(syms)})
    b = r61.book61(m, 2, 0.0)
    assert b is not None
    assert b[0] == pytest.approx((0.07 + 0.06) / 2 - (0.0 + 0.01) / 2)
    assert r61.book61(m, 3, 0.0) is None


def test_bar() -> None:
    assert r61.N_TESTS61 == 125
    assert abs(r61.ALPHA61 - 0.0004) < 1e-12
