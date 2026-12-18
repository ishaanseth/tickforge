"""Round 41: a stock future's price over its own share's close, on round 10's long-short book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r41  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

# the period contract (9 Jan) closes at 1.001 times each list's price
C = ctx({"A": [100.0] * 7, "B": [200.0] * 7, "C": [50.0] * 7, "D": [10.0] * 7})
CLOSES: r41.Closes = {1: {"A": 100.0, "B": 190.0, "C": 50.05 * 1.01}}


def test_basis_is_the_log_of_future_over_share_and_mismatches_are_dropped() -> None:
    idea = r41.make_idea(CLOSES)
    h = r10.Here(C, 1, 20200109)
    assert idea.score(h, "A", {}) == pytest.approx(math.log(1.001))
    assert math.isnan(idea.score(h, "B", {}))  # 200.2 / 190 is more than 5% dear: a mismatch
    assert idea.score(h, "C", {}) == pytest.approx(-math.log(1.01))
    assert math.isnan(idea.score(h, "D", {}))  # no share close
    assert math.isnan(idea.score(r10.Here(C, 2, 20200109), "A", {}))  # no closes read for that day
    assert [q["n"] for q in idea.grid] == [10, 20]


def test_check_counts_found_shares_and_mismatches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r41, "FIT10", (202001, 202001))
    ps = r10.periods10(C)
    moves = r10.Moves({202001: {"A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0}})
    out = r41.check41(C, ps, moves, CLOSES, r41.make_idea(CLOSES))
    assert out["universe"] == 4
    assert out["found"] == 3
    assert out["dropped"] == 1
    assert out["min_stocks"] == 2
    assert not out["passes_plan_check"]  # 75% found and a third dropped
    assert not out["n20_allowed"]


def test_bar() -> None:
    assert r41.N_TESTS41 == 105
    assert r41.ALPHA41 == 0.05 / 105
