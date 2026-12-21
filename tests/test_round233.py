"""Round 233: Wikipedia views of the Indian market's own pages, stopped before any data."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r233  # noqa: E402


def test_the_bar() -> None:
    assert r233.N_TESTS233 == 323
    assert abs(r233.ALPHA233 - 0.05 / 323) < 1e-12
