"""Round 141: selling option-active stock futures in the expiry week."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r141  # noqa: E402


def test_the_bar() -> None:
    assert r141.N_TESTS141 == 231
    assert abs(r141.ALPHA141 - 0.05 / 231) < 1e-12
