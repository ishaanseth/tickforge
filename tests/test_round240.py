"""Round 240: the FMCG shares against the Nifty after fear."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r240  # noqa: E402


def test_the_bar() -> None:
    assert r240.N_TESTS240 == 330
    assert abs(r240.ALPHA240 - 0.05 / 330) < 1e-12


def test_the_grid() -> None:
    assert [g["q"] for g in r240.GRID240] == [50, 75]
