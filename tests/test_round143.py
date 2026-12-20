"""Round 143: option-quiet against option-active stock futures, held all month."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r143  # noqa: E402


def test_the_bar() -> None:
    assert r143.N_TESTS143 == 233
    assert abs(r143.ALPHA143 - 0.05 / 233) < 1e-12
