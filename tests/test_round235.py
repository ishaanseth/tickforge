"""Round 235: the Nifty Next 50 against the Nifty after foreign selling."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r235  # noqa: E402


def test_the_bar() -> None:
    assert r235.N_TESTS235 == 325
    assert abs(r235.ALPHA235 - 0.05 / 325) < 1e-12


def test_the_grid() -> None:
    assert [g["cut"] for g in r235.GRID235] == ["median", "zero"]
