"""Round 26: round 8's delivery score on round 10's long-short stock-futures book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r26  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

C = ctx({"A": [100.0] * 7})


def here(t: int) -> r10.Here:
    return r10.Here(C, t, 20200109)


@pytest.fixture
def small(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r26, "WINDOW", 2)
    monkeypatch.setattr(r26, "HISTORY", 5)
    monkeypatch.setattr(r26, "MIN_WINDOW", 2)
    monkeypatch.setattr(r26, "MIN_HISTORY", 4)


@pytest.mark.usefixtures("small")
def test_recent_delivery_against_the_longer_mean() -> None:
    d = {"A": np.array([0.9, 0.3, 0.3, 0.3, 0.6, 0.6, 0.0])}
    idea = r26.make_idea(d, C.days)
    assert idea.score(here(5), "A", {}) == pytest.approx(0.6 - 2.1 / 5)  # days 1 to 5; day 0 and day 6 unused
    assert math.isnan(idea.score(here(3), "A", {}))  # not 5 days behind it
    assert math.isnan(idea.score(here(5), "B", {}))


@pytest.mark.usefixtures("small")
def test_too_few_delivery_figures_gives_no_score() -> None:
    nan = math.nan
    d = {"A": np.array([0.5, 0.5, 0.5, 0.5, nan, 0.5, 0.5]), "B": np.array([0.5, nan, nan] + [0.5] * 4)}
    idea = r26.make_idea(d, C.days)
    assert math.isnan(idea.score(here(5), "A", {}))  # 1 of 2 recent days
    assert math.isnan(idea.score(here(5), "B", {}))  # 3 of 5 days
    assert idea.score(here(6), "B", {}) == pytest.approx(0.0)  # days 2 to 6: 4 of 5


@pytest.mark.usefixtures("small")
def test_history_comes_from_the_longer_calendar() -> None:
    early = np.array([20190101, 20190102, 20190103])  # days before round 10's first
    dates = np.concatenate([early, C.days])
    d = {"A": np.array([0.2, 0.2, 0.2, 0.2, 0.2, 0.8, 0.8, 0.8, 0.8, 0.8])}
    idea = r26.make_idea(d, dates)
    assert idea.score(here(1), "A", {}) == pytest.approx(0.2 - 0.2)  # round 10's day 1 has 4 days behind it
    assert idea.score(here(3), "A", {}) == pytest.approx(0.8 - (0.2 * 3 + 0.8 * 2) / 5)  # dates 2 to 6


def test_bar() -> None:
    assert r26.N_TESTS26 == 90
    assert r26.ALPHA26 == 0.05 / 90
