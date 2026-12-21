"""Round 238: Indian pharma shares after the rupee weakens."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r238  # noqa: E402


def test_the_bar() -> None:
    assert r238.N_TESTS238 == 328
    assert abs(r238.ALPHA238 - 0.05 / 328) < 1e-12


def test_the_grid() -> None:
    assert [g["L"] for g in r238.GRID238] == [1, 3]
