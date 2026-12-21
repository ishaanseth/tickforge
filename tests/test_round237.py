"""Round 237: Indian IT shares after Nasdaq moves."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r237  # noqa: E402


def test_the_bar() -> None:
    assert r237.N_TESTS237 == 327
    assert abs(r237.ALPHA237 - 0.05 / 327) < 1e-12


def test_the_grid() -> None:
    assert [g["L"] for g in r237.GRID237] == [1, 3]
