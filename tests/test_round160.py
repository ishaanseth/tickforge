"""Round 160: continuing overreaction in the 200 most traded shares."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r160  # noqa: E402


def test_the_bar_and_years() -> None:
    assert r160.N_TESTS160 == 250
    assert abs(r160.ALPHA160 - 0.05 / 250) < 1e-12
    assert r160.FIT160 == (20100101, 20201231)
    assert r160.TEST160[0] == 20210101
