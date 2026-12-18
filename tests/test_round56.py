"""Round 56: dual momentum among Indian ETFs and gold."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r56  # noqa: E402


def test_choose_needs_to_beat_cash() -> None:
    close = np.array([[100.0, 100.0, 100.0, np.nan], [110.0, 103.0, 120.0, 50.0]])
    w = r56.choose(close, 1, 0, 2, 0.065, 12)
    assert w.tolist() == [0.5, 0.0, 0.5, 0.0]  # the second rose 3%, below 6.5%; the fourth has no history
    w1 = r56.choose(close, 1, 0, 1, 0.065, 12)
    assert w1.tolist() == [0.0, 0.0, 1.0, 0.0]
    assert r56.choose(close, 1, 0, 1, 0.30, 12).sum() == 0.0  # nothing beats 30%: all cash


def test_fix_splits() -> None:
    dates = np.array([1, 2, 3, 4])
    ret = np.array([np.nan, -0.90, 0.16, 0.01])
    idx = np.array([np.nan, 0.01, 0.17, 0.0])
    out, log = r56.fix_splits(ret, idx, dates)
    assert out[1] == pytest.approx(0.01)  # a missed 1:10 split
    assert out[2] == pytest.approx(0.16)  # a real big move the index shares
    assert [x["action"] for x in log] == ["replaced by the index", "kept"]
    out2, _ = r56.fix_splits(ret, None, dates)
    assert out2[1] == 0.0


def test_on_calendar_carries_forward() -> None:
    out = r56.on_calendar(np.array([1, 2, 3, 4]), np.array([2, 4]), np.array([10.0, 12.0]))
    assert np.isnan(out[0])
    assert out[1:].tolist() == [10.0, 10.0, 12.0]


def test_book_pays_costs_and_cash() -> None:
    dates = np.array([20200130, 20200131, 20200203, 20200204, 20200227, 20200228, 20200302, 20200303])
    close = np.array([[1.0], [1.0], [1.0], [1.0], [1.0], [1.2], [1.2], [1.2]])
    ret = r56.day_returns(close)
    d = r56.Data56(dates, close, ret, {}, np.ones_like(close, bool))
    r, held = r56.book56(d, 1, 1, cash=0.0)
    buy, _ = r56.side_costs56()
    assert r[6] == pytest.approx(-buy)  # bought at the close of 2 March after February's rise
    assert held[7, 0] == pytest.approx(1.0)
    assert r[7] == pytest.approx(0.0)


def test_bar() -> None:
    assert r56.N_TESTS56 == 120
    assert r56.ALPHA56 < 0.000417
