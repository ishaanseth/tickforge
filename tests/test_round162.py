"""Round 162: buying the biggest falls on heavy trading."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r162  # noqa: E402


def test_the_bar() -> None:
    assert r162.N_TESTS162 == 252
    assert abs(r162.ALPHA162 - 0.05 / 252) < 1e-12
