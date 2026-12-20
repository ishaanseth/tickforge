"""Round 104: shares linked in the news."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r104  # noqa: E402


def test_the_bar() -> None:
    assert r104.N_TESTS104 == 191
    assert abs(r104.ALPHA104 - 0.05 / 191) < 1e-12


def test_window_is_the_twelve_months_before() -> None:
    w = r104.window(20200130)
    assert w[0] == 201912
    assert w[-1] == 201901
    assert len(w) == 12


def test_pairs_drop_shared_names_and_links_need_three_articles() -> None:
    names = {"A": ["alpha"], "B": ["beta"], "C": ["beta"], "D": ["delta"]}
    lines = ["A\tB\t201912:2,202001:9", "B\tC\t201912:50", "A\tD\t201906:1,201907:1,201908:1"]
    pairs = r104.load_pairs(lines, names)
    assert ("B", "C") not in pairs
    lk = r104.links(pairs, 20200130)
    assert lk["A"] == {"D": 3}  # the January articles are in the month of the day, so not counted
    assert "B" not in lk


def test_linked_return_is_weighted_and_needs_two_links() -> None:
    assert math.isclose(r104.linked_return({"X": 1, "Y": 3}, {"X": 0.04, "Y": 0.0}), 0.01)
    assert math.isnan(r104.linked_return({"X": 1, "Y": 3}, {"X": 0.04, "Y": math.nan}))
