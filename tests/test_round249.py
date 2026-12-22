"""Round 249: selling index straddles across US Federal Reserve announcements."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r249  # noqa: E402


def test_the_bar() -> None:
    assert r249.N_TESTS249 == 339
    assert abs(r249.ALPHA249 - 0.05 / 339) < 1e-12


def test_entry_on_or_before_and_exit_after() -> None:
    days = [20200102, 20200103, 20200106, 20200107]
    assert r249.legs_for(days, 20200103) == (20200103, 20200106)
    assert r249.legs_for(days, 20200104) == (20200103, 20200106)
    assert r249.legs_for(days, 20200107) is None


def test_empty_months_count_as_zero() -> None:
    m, x = r249.monthly([], 202001, 202002)
    assert list(m) == [202001, 202002]
    assert list(x) == [0.0, 0.0]
