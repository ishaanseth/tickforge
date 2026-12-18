"""Round 50: four stock-futures signals combined."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r50  # noqa: E402


def test_combine_averages_ranks_over_complete_rows() -> None:
    table = {
        "A": [1.0, 30.0],
        "B": [2.0, 20.0],
        "C": [3.0, 10.0],
        "D": [4.0, math.nan],  # incomplete, left out
        "E": [],
    }
    out = r50.combine(table)
    assert set(out) == {"A", "B", "C"}
    assert out["A"] == pytest.approx((1 / 3 + 3 / 3) / 2)
    assert out["B"] == pytest.approx((2 / 3 + 2 / 3) / 2)
    assert out["C"] == pytest.approx((3 / 3 + 1 / 3) / 2)


def test_combine_ties_and_scale() -> None:
    out = r50.combine({"A": [5.0, 1.0], "B": [5.0, 2.0], "C": [1.0, 1000.0]})
    assert out["A"] == pytest.approx((2.5 / 3 + 1 / 3) / 2)
    assert out["B"] == pytest.approx((2.5 / 3 + 2 / 3) / 2)
    assert out["C"] == pytest.approx((1 / 3 + 3 / 3) / 2)
    assert r50.combine({}) == {}


def test_bar() -> None:
    assert r50.N_TESTS50 == 114
    assert pytest.approx(0.05 / 114) == r50.ALPHA50
    assert r50.BETA_WINDOW == 60
