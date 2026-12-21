"""Round 196: the 2-day RSI pullback rule on Nifty futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r196  # noqa: E402


def test_the_bar() -> None:
    assert r196.N_TESTS196 == 286
    assert abs(r196.ALPHA196 - 0.05 / 286) < 1e-12


def test_rsi_extremes() -> None:
    r = r196.rsi(np.array([10.0, 11.0, 12.0, 13.0, 12.0]))
    assert math.isnan(r[1])
    assert r[2] == 100.0
    assert math.isclose(r[4], 50.0)


def test_states_hold_between_thresholds() -> None:
    st = r196.states(np.array([np.nan, 50.0, 4.0, 40.0, 75.0, 40.0]), 5.0)
    assert math.isnan(st[0])
    assert st.tolist()[1:] == [-1.0, 1.0, 1.0, -1.0, -1.0]
