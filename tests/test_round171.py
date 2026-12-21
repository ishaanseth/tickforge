"""Round 171: the four weak signals combined, ranked against beta."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r171  # noqa: E402


def test_the_bar() -> None:
    assert r171.N_TESTS171 == 261
    assert abs(r171.ALPHA171 - 0.05 / 261) < 1e-12
