"""Round 19: round 18's volume ratio on round 10's long-short stock-futures book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r19  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402


def here(t: int) -> r10.Here:
    return r10.Here(ctx({"A": [100.0] * 7}), t, 20200109)


def test_volume_ratio_against_the_days_before(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r19, "WINDOW", 2)
    monkeypatch.setattr(r19, "BASE_DAYS", 4)
    v = {"A": np.array([1.0, 1.0, 1.0, 1.0, 3.0, 5.0, 99.0]), "B": np.array([np.nan, 2.0, 2.0, 2.0, 2.0, 1.0, 1.0])}
    idea = r19.make_idea(v)
    assert idea.score(here(5), "A", {}) == pytest.approx(3.0)  # (3 + 5) / 2 over 1, less 1; day 6 not used
    assert math.isnan(idea.score(here(4), "A", {}))  # not 6 days behind it
    assert idea.score(here(6), "B", {}) == pytest.approx(-0.5)  # day 0, outside both windows, is not needed
    assert math.isnan(idea.score(here(5), "C", {}))


def test_too_few_priced_days_gives_no_score(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r19, "WINDOW", 2)
    monkeypatch.setattr(r19, "BASE_DAYS", 4)
    v = {"A": np.array([1.0, np.nan, np.nan, 1.0, 1.0, 1.0, 1.0])}
    assert math.isnan(r19.make_idea(v).score(here(5), "A", {}))  # base window priced on 2 of 4 days


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 83) == r19.ALPHA19
    assert r19.make_idea({}).grid == [{"n": 10}, {"n": 20}]
