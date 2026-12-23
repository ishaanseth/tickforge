"""Crypto round C2: calendar holdings and price signals that look only backwards."""

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c2


def test_weekend_and_turn_of_month() -> None:
    dates = np.array([20201225, 20201226, 20201227, 20201228, 20201230, 20201231, 20210101, 20210103, 20210104])
    c = np.ones(len(dates))
    assert list(c2.holding(dates, c, "weekend")) == [0, 1, 1, 0, 0, 0, 0, 1, 0]
    assert list(c2.holding(dates, c, "turn_of_month")) == [0, 0, 0, 0, 1, 1, 1, 1, 0]


def test_big_drop_waits_and_holds_five_days() -> None:
    c = np.array([100, 100, 90, 90, 90, 90, 90, 90, 90, 90.0])
    dates = np.arange(20200101, 20200111)
    h = c2.holding(dates, c, "big_drop")
    assert list(h) == [0, 0, 0, 0, 1, 1, 1, 1, 1, 0]


def test_price_signals_ignore_the_future() -> None:
    rng = np.random.default_rng(1)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.04, 300)))
    start = date(2019, 1, 1)
    d = np.array([int((start + timedelta(days=k)).strftime("%Y%m%d")) for k in range(300)])
    for idea in ("big_drop", "rsi2"):
        a = c2.holding(d, c, idea)
        b = c2.holding(d, np.concatenate([c[:200], c[200:] * 3]), idea)
        assert np.array_equal(a[:202], b[:202])
