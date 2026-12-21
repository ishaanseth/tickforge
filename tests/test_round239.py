"""Round 239: Indian auto shares after oil falls."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r239  # noqa: E402


def test_the_bar() -> None:
    assert r239.N_TESTS239 == 329
    assert abs(r239.ALPHA239 - 0.05 / 329) < 1e-12


def test_the_grid() -> None:
    assert [g["L"] for g in r239.GRID239] == [1, 3]
