"""Round 156: shares that hold up when liquidity dries up."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r156  # noqa: E402


def test_the_bar() -> None:
    assert r156.N_TESTS156 == 246
    assert abs(r156.ALPHA156 - 0.05 / 246) < 1e-12
