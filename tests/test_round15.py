"""Round 15: betting against beta, lottery stocks and steady winners in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r15  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402


def here(cash: dict[str, list[float]], mkt: list[float]) -> r10.Here:
    c = ctx({s: [100.0] * 7 for s in cash}, cash)
    c.mkt = np.array(mkt)
    return r10.Here(c, 6, 20200109)


def test_beta_is_minus_the_slope_on_the_market() -> None:
    m = [0.01, -0.02, 0.015, -0.005, 0.02, -0.01, 0.0]
    h = here({"A": [2 * x for x in m], "B": [0.5 * x + 0.001 for x in m]}, m)
    assert r15.beta(h, "A", {"window": 5}) == pytest.approx(-2.0)
    assert r15.beta(h, "B", {"window": 5}) == pytest.approx(-0.5)
    assert math.isnan(r15.beta(h, "A", {"window": 8}))  # not enough history


def test_beta_uses_only_days_up_to_the_signal_day() -> None:
    m = [0.01, -0.02, 0.015, -0.005, 0.02, -0.01, 0.0]
    h = here({"A": [2 * x for x in m]}, m)
    h2 = r10.Here(h.c, 4, h.expiry)
    before = r15.beta(h2, "A", {"window": 4})
    h.c.cash["A"][5:] = [9.0, 9.0]  # later days change nothing
    assert r15.beta(h2, "A", {"window": 4}) == pytest.approx(before)


def test_lottery_and_steady_scores(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r15, "MAX_DAYS", 5)
    monkeypatch.setattr(r15, "MAX_NEED", 4)
    monkeypatch.setattr(r15, "STEADY_DAYS", 5)
    h = here({"A": [0.0, 0.0, 0.01, 0.08, -0.01, 0.02, math.nan]}, [0.0] * 7)
    assert r15.lottery(h, "A", {}) == pytest.approx(-0.08)
    assert r15.steady(h, "A", {}) == pytest.approx((3 - 1) / 4)
    h.c.cash["A"][3:] = math.nan
    assert math.isnan(r15.lottery(h, "A", {}))


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 77) == r15.ALPHA15
    assert sum(len(i.grid) for i in r15.IDEAS15.values()) == 8
