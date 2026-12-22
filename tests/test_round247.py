"""Round 247: selling index straddles across RBI policy days."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r247  # noqa: E402


def test_the_bar() -> None:
    assert r247.N_TESTS247 == 337
    assert abs(r247.ALPHA247 - 0.05 / 337) < 1e-12


def test_entry_and_exit_days() -> None:
    days = [20200102, 20200103, 20200106, 20200107]
    assert r247.legs_for(days, 20200106) == (20200103, 20200106)
    assert r247.legs_for(days, 20200105) == (20200103, 20200106)
    assert r247.legs_for(days, 20200102) is None


def test_off_cycle_meetings_dropped() -> None:
    ann = r247.announcements()
    assert 20200327 not in ann
    assert 20220504 not in ann
    assert 20200206 in ann


def test_empty_months_count_as_zero() -> None:
    m, x = r247.monthly([], 202001, 202003)
    assert list(m) == [202001, 202002, 202003]
    assert list(x) == [0.0, 0.0, 0.0]
