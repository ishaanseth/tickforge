"""Round 44: the cheap-against-dear futures score taken on the entry day."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r44  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

# the period contract (9 Jan) closes at 1.001 times each list's price; 3 Jan is the signal, 6 Jan the entry
C = ctx({"A": [100.0, 100, 110, 110, 110, 110, 110], "B": [100.0] * 7, "C": [100.0] * 7})
CLOSES = {1: {"A": 100.0, "B": 100.0}, 2: {"A": 110.0, "B": 90.0, "C": 101.101}}


def test_score_uses_the_entry_day_and_reverses_the_sign() -> None:
    idea = r44.make_idea(CLOSES)
    h = r10.Here(C, 1, 20200109)  # round 10 hands the score the signal day
    assert idea.score(h, "A", {}) == pytest.approx(-math.log(1.001))  # 110.11 over 110 on the entry day
    assert math.isnan(idea.score(h, "B", {}))  # 100.1 over 90: a mismatch
    assert idea.score(h, "C", {}) == pytest.approx(math.log(1.01))  # cheap by 1%, so a high score


def test_check_reads_the_entry_day(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r44, "FIT10", (202001, 202001))
    ps = r10.periods10(C)
    moves = r10.Moves({202001: {"A": 0.0, "B": 0.0, "C": 0.0}})
    out = r44.check44(C, ps, moves, CLOSES, r44.make_idea(CLOSES))
    assert (out["universe"], out["found"], out["dropped"], out["min_stocks"]) == (3, 3, 1, 2)
    assert not out["passes_plan_check"]


def test_bar_and_pass() -> None:
    assert r44.ALPHA44 == 0.05 / 108
    main = {"mean_month": 0.01, "years_up": 5, "years": 6, "p_one_sided": 0.0001}
    assert r44.passes44(main, {"mean_month": 0.002})
    assert not r44.passes44(main, {"mean_month": -0.002})
