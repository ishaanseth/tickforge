"""Round 202: the quarter's losers, held for two weeks or a month."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r202  # noqa: E402


def test_the_bar_and_grid() -> None:
    assert r202.N_TESTS202 == 292
    assert abs(r202.ALPHA202 - 0.05 / 292) < 1e-12
    assert r202.N202 == 20
    assert [g["hold"] for g in r202.GRID202] == [10, 21]
