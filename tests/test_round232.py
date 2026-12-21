"""Round 232: the Nifty in results season."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r232  # noqa: E402


def test_the_bar() -> None:
    assert r232.N_TESTS232 == 322
    assert abs(r232.ALPHA232 - 0.05 / 322) < 1e-12


def test_the_sign_is_for_the_next_month() -> None:
    assert r232.season_sign(201912) == 1.0  # January follows
    assert r232.season_sign(202002) == -1.0  # March follows
    assert r232.season_sign(202003) == 1.0  # April follows
    assert [r232.season_sign(202000 + m) for m in range(1, 13)].count(-1.0) == 4
