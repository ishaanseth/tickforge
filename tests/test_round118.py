"""Round 118: fading joint news coverage."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r118  # noqa: E402


def test_the_bar() -> None:
    assert r118.N_TESTS118 == 205
    assert abs(r118.ALPHA118 - 0.05 / 205) < 1e-12
