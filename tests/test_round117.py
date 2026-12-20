"""Round 117: news network degree."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r117  # noqa: E402


def test_the_bar() -> None:
    assert r117.N_TESTS117 == 204
    assert abs(r117.ALPHA117 - 0.05 / 204) < 1e-12


def test_last_whole_month() -> None:
    assert r117.last_month(20200130) == 201912
    assert r117.last_month(20200827) == 202007


def test_degree_counts_distinct_links_and_articles() -> None:
    pairs = {("A", "B"): {201912: 2}, ("A", "C"): {201912: 1, 202001: 5}, ("B", "C"): {201911: 4}}
    d = r117.degrees(pairs, 201912)
    assert d["A"] == (2, 3)
    assert d["B"] == (1, 2)
    assert d["C"] == (1, 1)
