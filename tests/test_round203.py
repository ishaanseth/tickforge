"""Round 203: the quarter's losers among all liquid NSE shares, over the next quarter's first week."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r203  # noqa: E402


def test_the_bar() -> None:
    assert r203.N_TESTS203 == 293
    assert abs(r203.ALPHA203 - 0.05 / 293) < 1e-12


def test_quarter_ends() -> None:
    days = np.array([20200330, 20200331, 20200401, 20200630, 20200701, 20200731, 20200803])
    assert r203.quarter_ends(days) == [1, 3]
