"""Round 225: buying stock futures in the month their results are due."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r225  # noqa: E402


def test_the_bar() -> None:
    assert r225.N_TESTS225 == 315
    assert abs(r225.ALPHA225 - 0.05 / 315) < 1e-12


def test_results_day_is_the_busiest_day_of_each_quarter() -> None:
    rows = ["ABC\t20190115:1:0.5,20190128:4:1.0,20190130:4:2.0,20190420:1:0.0,20190722:2:0.1,20190723:2:0.3", ""]
    days = r225.results_days(rows)
    # Q1: the earliest of the two busiest days; Q2: one article only, dropped; Q3: the earlier tie
    assert days == {"ABC": [20190128, 20190722]}


def test_due_uses_the_lag_and_the_period_bounds() -> None:
    days = {"ABC": [20190128], "XYZ": [20190722]}
    assert r225.due(days, 364, 20200101, 20200130) == ["ABC"]  # 2019-01-28 + 364 days = 2020-01-27
    assert r225.due(days, 364, 20200127, 20200130) == []  # the start day itself is excluded
    assert r225.due(days, 91, 20191001, 20191031) == ["XYZ"]  # 2019-07-22 + 91 days = 2019-10-21


def test_test_file_rows() -> None:
    assert r225.read_days(["ABC\t20210128,20210430", "", "XYZ\t"]) == {"ABC": [20210128, 20210430], "XYZ": []}
