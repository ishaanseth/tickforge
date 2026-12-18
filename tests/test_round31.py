"""Round 31: the 52-week high on round 10's long-short stock-futures book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r31  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

C = ctx({"A": [100.0] * 7})


def here(t: int) -> r10.Here:
    return r10.Here(C, t, 20200109)


def test_price_over_its_high(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r31, "HISTORY", 3)
    monkeypatch.setattr(r31, "MIN_DAYS", 2)
    nan = math.nan
    ret = {"A": np.array([0.5, 0.1, -0.5, nan, 0.2, nan, nan])}
    idea = r31.make_idea(ret, C.days)
    assert idea.score(here(2), "A", {}) == pytest.approx(0.5)  # 1.5, 1.65, 0.825: down half from the high
    assert idea.score(here(3), "A", {}) == pytest.approx(0.5)  # day 3 had no return, so no move
    assert idea.score(here(4), "A", {}) == pytest.approx(1.0)  # 0.5, 0.5, 0.6: at its high
    assert math.isnan(idea.score(here(6), "A", {}))  # only day 4 traded in days 4 to 6
    assert math.isnan(idea.score(here(1), "A", {}))  # not 3 days behind it
    assert math.isnan(idea.score(here(4), "B", {}))


def test_bar() -> None:
    assert r31.N_TESTS31 == 95
    assert r31.ALPHA31 == 0.05 / 95
