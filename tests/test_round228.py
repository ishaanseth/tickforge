"""Round 228: following foreign investors into sectors, 2016 to 2020."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r228  # noqa: E402


def test_the_bar() -> None:
    assert r228.N_TESTS228 == 318
    assert abs(r228.ALPHA228 - 0.05 / 318) < 1e-12


def test_the_fit_years() -> None:
    assert r228.FIT228 == (20160101, 20201231)
    assert r228.FIT228[0] > r228.FIRST228
