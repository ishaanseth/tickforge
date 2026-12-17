"""Round 20: sell the most neglected stock futures, buy Nifty futures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common  # noqa: E402
import r10  # noqa: E402
import r20  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

IDEA = r10.Idea10(lambda *_: 0.0, [{"n": 1}])


def test_most_neglected_takes_the_lowest_scores_that_can_be_held() -> None:
    sc = {"A": -0.5, "B": 0.4, "C": -0.9, "D": 0.0, "E": -2.0}
    held = {"A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0}  # E has no return, so it is not a candidate
    assert r20.most_neglected(sc, held, 1) == ["C"]
    assert r20.most_neglected(sc, held, 2) is None  # 4 candidates, 8 needed


def test_book_is_nifty_less_the_sold_stocks_less_both_costs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r20, "N20", 1)
    sc = {"LO": -0.8, "M1": -0.1, "M2": 0.2, "HI": 1.0}
    held = {"LO": -0.04, "M1": 0.01, "M2": 0.01, "HI": 0.05}
    monkeypatch.setattr(r10, "scores", lambda *_: sc)
    monkeypatch.setattr(r10, "market_by_period", lambda c, ps: {p.month: 0.01 for p in ps})
    c = ctx({"A": [100.0] * 7})
    p = r10.periods10(c)[0]
    run = r20.run20(c, [p], r10.Moves({p.month: held}), IDEA)
    buy, sell = r5common.side_costs("nifty")
    assert run.long[0] == pytest.approx(0.01 - buy - sell)
    assert run.short[0] == pytest.approx(0.04 - r10.side_cost10())
    assert run.net[0] == pytest.approx(run.long[0] + run.short[0])
    assert run.skipped == 0


def test_too_few_stocks_holds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r10, "scores", lambda *_: {"A": -1.0, "B": -2.0})
    monkeypatch.setattr(r10, "market_by_period", lambda c, ps: {p.month: 0.03 for p in ps})
    c = ctx({"A": [100.0] * 7})
    p = r10.periods10(c)[0]
    run = r20.run20(c, [p], r10.Moves({p.month: {"A": 0.0, "B": 0.0}}), IDEA)
    assert run.skipped == 1
    assert run.net[0] == 0.0


def test_bar_and_rule() -> None:
    assert pytest.approx(0.05 / 84) == r20.ALPHA20
    assert r20.N20 == 20
    assert r20.nifty_cost(2.0) == pytest.approx(2 * r20.nifty_cost())
