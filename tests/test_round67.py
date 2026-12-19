"""Round 67: put skew and futures carry on the long fit."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r67  # noqa: E402


def test_carry_direction_is_set_by_the_plan_not_fitted() -> None:
    assert {q["side"] for q in r67.IDEAS67["carry"].grid} == {"low"}
    assert [q["n"] for q in r67.IDEAS67["skew"].grid] == [10, 20]


def test_bar() -> None:
    assert r67.N_TESTS67 == 134
    assert abs(r67.ALPHA67 - 0.05 / 134) < 1e-12
