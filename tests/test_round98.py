"""Round 98: fading retail enthusiasm."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r98  # noqa: E402


def test_the_bar() -> None:
    assert r98.N_TESTS98 == 185
    assert abs(r98.ALPHA98 - 0.05 / 185) < 1e-12


def test_ranks_and_combine() -> None:
    assert r98.ranks({"a": 3.0, "b": 1.0, "c": math.nan, "d": 2.0}) == {"b": 0.0, "d": 0.5, "a": 1.0}
    parts = [{"a": 1.0, "b": 2.0}, {"a": 5.0, "b": 4.0, "c": 9.0}, {"c": 1.0}]
    got = r98.combine(parts)
    assert got == {"a": 0.25, "b": 0.5, "c": 0.75}
    assert r98.combine([{"a": 1.0}, {"b": 1.0}]) == {}  # each share has only one part
