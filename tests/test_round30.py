"""Round 30: Amihud illiquidity on round 10's long-short stock-futures book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r30  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

C = ctx({"A": [100.0] * 7})


def here(t: int) -> r10.Here:
    return r10.Here(C, t, 20200109)


def test_mean_absolute_return_per_rupee(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r30, "HISTORY", 3)
    monkeypatch.setattr(r30, "MIN_DAYS", 2)
    nan = math.nan
    ret = {"A": np.array([0.5, 0.02, -0.01, nan, 0.04, 0.0, 0.5])}
    value = {"A": np.array([1.0, 1e9, 1e9, 1e9, 2e9, 0.0, 1.0])}
    idea = r30.make_idea(ret, value, C.days)
    assert idea.score(here(2), "A", {}) == pytest.approx((0.5e9 + 0.02 + 0.01) / 3)  # days 0 to 2, scaled by 1e9
    assert idea.score(here(4), "A", {}) == pytest.approx((0.01 + 0.02) / 2)  # day 3 had no return
    assert math.isnan(idea.score(here(5), "A", {}))  # day 3 no return, day 5 nothing traded: 1 of 3
    assert math.isnan(idea.score(here(1), "A", {}))  # not 3 days behind it
    assert math.isnan(idea.score(here(4), "B", {}))


def test_bar() -> None:
    assert r30.N_TESTS30 == 94
    assert r30.ALPHA30 == 0.05 / 94
