"""Round 95: US Treasury yields as a leading sign for the Nifty."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r95  # noqa: E402


def test_the_bar_and_grid() -> None:
    assert r95.N_TESTS95 == 180
    assert [g["hold"] for g in r95.GRID95] == [5, 20]


def test_the_windows() -> None:
    assert r95.FIT95 == (201002, 202012)
    assert r95.TEST95 == (202101, 202611)
    assert abs(r95.ALPHA95 - 0.05 / 180) < 1e-12
