"""Round 100: selling options on shares in the news."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r100  # noqa: E402


def test_the_bar_and_grid() -> None:
    assert r100.N_TESTS100 == 187
    assert abs(r100.ALPHA100 - 0.05 / 187) < 1e-12
    assert [g["k"] for g in r100.make_idea({}).grid] == [10, 20]
