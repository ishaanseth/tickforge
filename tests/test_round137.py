"""Round 137: selling new stock-futures entrants."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r137  # noqa: E402


def test_the_bar() -> None:
    assert r137.N_TESTS137 == 227
    assert abs(r137.ALPHA137 - 0.05 / 227) < 1e-12


def test_entries_need_a_gap_and_renames_are_dropped() -> None:
    g = r137.GAP
    days = list(range(20200101, 20200101 + g + 5))
    present = [{"OLD", "A"}] * (g + 1) + [{"NEW", "A", "B"}] * 4
    isins = {"OLD": "INE1", "NEW": "INE1", "A": "INE2", "B": "INE3"}
    ent = r137.entries(present, days, lambda d, s: isins[s])
    assert ent == [(days[g + 1], "B")]  # NEW is OLD renamed; A was always there


def test_flagged_counts_the_signal_day_and_w_days_back() -> None:
    ent = [(20200131, "X"), (20191103, "Y")]
    assert r137.flagged(ent, 20200131, 90) == ["X", "Y"]
    assert r137.flagged(ent, 20200131, 30) == ["X"]
