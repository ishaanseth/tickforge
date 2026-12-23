"""Round 260: Donchian breakouts and Bollinger Band reversals on every stock future."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r260  # noqa: E402


def test_the_bar() -> None:
    assert r260.N_TESTS260 == 358


def test_donchian_enters_on_a_new_20_day_high_and_exits_on_a_10_day_low() -> None:
    c = np.r_[np.full(25, 100.0), 110.0, 111.0, np.full(3, 100.5), 90.0][:, None]
    p = r260.donchian(c + 0.5, c - 0.5, c)
    assert p[24, 0] == 0.0
    assert p[25, 0] == 1.0
    assert p[30, 0] == -1.0
