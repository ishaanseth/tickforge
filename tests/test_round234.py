"""Round 234: Indian metal shares after copper moves."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r234  # noqa: E402


def test_the_bar() -> None:
    assert r234.N_TESTS234 == 324
    assert abs(r234.ALPHA234 - 0.05 / 324) < 1e-12


def test_the_grid() -> None:
    assert [g["L"] for g in r234.GRID234] == [1, 3]
