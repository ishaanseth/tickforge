"""Round 164: buying shares with no day of heavy trading."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r164  # noqa: E402


def test_the_bar() -> None:
    assert r164.N_TESTS164 == 254
    assert abs(r164.ALPHA164 - 0.05 / 254) < 1e-12
