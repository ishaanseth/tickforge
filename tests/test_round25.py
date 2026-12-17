"""Round 25: shares against their usual companions on round 10's long-short stock-futures book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r25  # noqa: E402


@pytest.fixture
def small(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r25, "WINDOW", 2)
    monkeypatch.setattr(r25, "BASE_DAYS", 4)
    monkeypatch.setattr(r25, "PEERS", 1)


@pytest.mark.usefixtures("small")
def test_companion_is_the_most_correlated_share() -> None:
    # days 0-3 pick companions, days 4-5 are the recent window, day 6 is never used
    cash = {
        "A": np.array([0.01, -0.01, 0.02, -0.02, 0.00, 0.00, 9.0]),
        "B": np.array([0.02, -0.02, 0.04, -0.04, 0.10, 0.00, 9.0]),  # moves with A, then ran ahead
        "C": np.array([-0.01, 0.01, -0.02, 0.02, -0.05, 0.00, 9.0]),  # moves against A
    }
    gaps = r25.peer_gaps(cash, ["A", "B", "C"], 5)
    assert gaps["A"] == pytest.approx(0.10)  # B rose 10%, A did not: A lagged its companion
    assert gaps["B"] == pytest.approx(-0.10)  # B's companion is A
    assert gaps["C"] == pytest.approx(0.0 - (-0.05))  # A and B tie at -1, so A by name; A was flat
    assert r25.peer_gaps(cash, ["A", "B", "C"], 4) == {}  # not 6 days behind day 4


@pytest.mark.usefixtures("small")
def test_shares_short_of_priced_days_get_no_score_and_are_no_companion() -> None:
    nan = math.nan
    cash = {
        "A": np.array([0.01, -0.01, 0.02, -0.02, 0.00, 0.00]),
        "B": np.array([0.02, nan, nan, -0.04, 0.10, 0.00]),  # priced on 2 of 4 companion days
        "C": np.array([0.01, -0.02, 0.02, -0.01, 0.03, nan]),  # priced on 1 of 2 recent days
        "D": np.array([0.02, -0.01, 0.03, -0.02, 0.04, 0.00]),
    }
    gaps = r25.peer_gaps(cash, ["A", "B", "C", "D", "E"], 5)
    assert set(gaps) == {"A", "D"}  # B lacks companion days, C lacks recent days, E has no prices
    assert gaps["A"] == pytest.approx(0.04)  # D is A's only usable companion
    assert gaps["D"] == pytest.approx(-0.04)


def test_bar() -> None:
    assert r25.N_TESTS25 == 89
    assert r25.ALPHA25 == 0.05 / 89
