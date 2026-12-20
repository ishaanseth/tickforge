"""Round 121: buying stock futures after a large one-month fall."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r121  # noqa: E402


def test_the_bar() -> None:
    assert r121.N_TESTS121 == 210
    assert abs(r121.ALPHA121 - 0.05 / 210) < 1e-12


def test_events_need_a_quiet_spell() -> None:
    months = [201601, 201602, 201603, 201604]
    rets = {201601: {"A": -0.25}, 201602: {"A": -0.30, "B": -0.19}, 201603: {"B": -0.20}, 201604: {}}
    ev = r121.events(months, rets)
    assert ev[201601] == ["A"]  # no earlier periods to look back on
    assert ev[201602] == []  # A fell in the period before, B fell less than 20%
    assert ev[201603] == ["B"]


def test_held_uses_the_periods_already_ended() -> None:
    months = [1, 2, 3, 4]
    ev = {1: ["A"], 2: ["B"], 3: ["C"], 4: ["D"]}
    assert r121.held(months, ev, 3, 1) == ["C"]
    assert r121.held(months, ev, 3, 2) == ["B", "C"]
    assert r121.held(months, ev, 1, 6) == ["A"]
