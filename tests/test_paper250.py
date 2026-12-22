"""Round 250's paper record."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import paper250  # noqa: E402
import r250  # noqa: E402


def test_same_costs_and_measures_as_the_research_code() -> None:
    assert abs(paper250.round_trip() - r250.round_trip()) < 1e-15
    assert paper250.FEATURES == r250.FEATURES
    assert paper250.N == 10


def test_record_starts_in_january_2027() -> None:
    assert paper250.PAPER_START == 202701
    assert paper250.ORDERS_FROM == 20261231


def test_rank_row_matches_research_rank() -> None:
    x = np.array([1.0, 2.0, np.nan, 3.0])
    m = np.array([True, True, True, True])
    assert list(paper250.rank_row(x, m)) == list(r250.rank_cs(x[None, :], m[None, :])[0])
