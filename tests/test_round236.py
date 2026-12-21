"""Round 236: the midcaps against the Nifty after fear."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r236  # noqa: E402


def test_the_bar() -> None:
    assert r236.N_TESTS236 == 326
    assert abs(r236.ALPHA236 - 0.05 / 326) < 1e-12


def test_the_grid() -> None:
    assert [g["q"] for g in r236.GRID236] == [50, 75]
