"""Round 166: selling stock futures after a jump on heavy trading."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r166  # noqa: E402


def test_the_bar() -> None:
    assert r166.N_TESTS166 == 256
    assert abs(r166.ALPHA166 - 0.05 / 256) < 1e-12
