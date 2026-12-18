"""Round 48: pairs trading in stock futures."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r48  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def panel(rets: np.ndarray) -> tuple[r8.Panel, r8.Signals]:
    p = toy(rets)
    return p, r8.signals(p)


def test_forms_the_closest_pairs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r48, "FORM", 50)
    rng = np.random.default_rng(0)
    common = rng.normal(0, 0.01, 60)
    rets = rng.normal(0, 0.01, (60, 4))
    rets[:, 1] = common + rng.normal(0, 0.001, 60)
    rets[:, 3] = common + rng.normal(0, 0.001, 60)  # shares 1 and 3 move together
    p, s = panel(rets)
    fut = np.ones(rets.shape, bool)
    pairs, n = r48.form(p, s, fut, 59, 1)
    assert n == 4
    assert (pairs[0].a, pairs[0].b) == (1, 3)
    fut[:, 3] = False  # without a future, share 3 can't be paired
    pairs, n = r48.form(p, s, fut, 59, 1)
    assert n == 3
    assert 3 not in (pairs[0].a, pairs[0].b)


def test_opens_the_day_after_the_gap_and_closes_the_day_after_the_cross() -> None:
    n_days = 20
    rets = np.zeros((n_days, 2))
    rets[3, 0] = 0.10  # share 0 jumps 10% on day 3, so the gap opens
    rets[8, 1] = 0.10  # share 1 catches up on day 8, so they meet
    rets[9, 1] = 0.01  # held one more day, closed at that close
    p, s = panel(rets)
    fut = np.ones(rets.shape, bool)
    days = np.arange(1, n_days)
    trades = r48.trade_pair(s, fut, r48.Pair(0, 1, 0.02), 0, days)
    assert [(t.sign, t.open_, t.close) for t in trades] == [(1.0, 4, 9)]  # gap 0 at day 8 counts as crossed
    book = r48.book48(p, trades, 1)
    w = 1.0 / r48.PORTFOLIOS
    side = r10_side(p)
    assert book[8] == pytest.approx(w * 0.10)  # short share 0, long share 1, which rose 10%
    assert book[4] == pytest.approx(-w * side)
    assert book[9] == pytest.approx(w * 0.01 - w * side)
    fut[6:, 1] = False  # share 1 loses its future: the pair closes on the last day it has one
    trades = r48.trade_pair(s, fut, r48.Pair(0, 1, 0.02), 0, days)
    assert [(t.open_, t.close) for t in trades] == [(4, 5)]


def r10_side(p: r8.Panel) -> float:
    import r10

    return r10.side_cost10(p.cost_scale)


def test_rolls_and_bar() -> None:
    rets = np.zeros((20, 2))
    p, _ = panel(rets)
    p = replace(p, expiry=np.array([6, 7]))
    tr = r48.Trade(0, 1, 1.0, 4, 9)
    book = r48.book48(p, [tr], 1)
    side = r10_side(p)
    w = 1.0 / r48.PORTFOLIOS
    assert book[6] == pytest.approx(-2 * w * side)
    assert book[7] == pytest.approx(-2 * w * side)
    assert r48.N_TESTS48 == 112
    assert pytest.approx(0.05 / 112) == r48.ALPHA48
