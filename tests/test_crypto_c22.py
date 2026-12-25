"""Crypto round C22: parsing the cached on-chain series, week alignment, the value signal, the thirds book and its
timing, and the TDS charge."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c14
import c22


def test_base_and_multiplier() -> None:
    assert c22.base_of("1000PEPEUSDT") == ("PEPE", 1e3)
    assert c22.base_of("1000000MOGUSDT") == ("MOG", 1e6)
    assert c22.base_of("1INCHUSDT") == ("1INCH", 1.0)
    assert c22.base_of("LINKUSDT") == ("LINK", 1.0)


def test_parse_carries_supply_and_rejects_overlaps() -> None:
    s = c22.parse(["AAA|x|10:5:100;11:6;12:7:90", "AAA|y|13:8:50"])
    assert s["AAA"][11] == (6.0, 100.0)
    assert s["AAA"][12] == (7.0, 90.0)
    assert s["AAA"][13] == (8.0, 50.0)
    try:
        c22.parse(["AAA|x|10:5:100", "AAA|y|10:5:100"])
    except ValueError:
        pass
    else:
        raise AssertionError("overlap not caught")


def test_sunday_reads_the_week_that_ends_on_it() -> None:
    assert c22.week_of_sunday(20200112) == 0  # Monday 6 Jan to Sunday 12 Jan 2020
    assert c22.week_of_sunday(20200119) == 1
    assert c22.week_of_sunday(20200531) == 20


def test_value_needs_positive_inputs() -> None:
    act = np.array([[10.0, 0.0, 10.0, 10.0]])
    sup = np.array([[100.0, 100.0, -5.0, 100.0]])
    px = np.array([[2.0, 2.0, 2.0, 2000.0]])
    v = c22.value(act, sup, px, np.array([1.0, 1.0, 1.0, 1000.0]))
    assert np.isclose(v[0, 0], 10 / 200)
    assert np.isnan(v[0, 1])
    assert np.isnan(v[0, 2])
    assert np.isclose(v[0, 3], 10 / 200)  # 1000X contract priced per 1000 tokens


def test_thirds_long_cheap_short_dear() -> None:
    score = np.array([5.0, 1, 9, 3, 7, 2, 8, 0, 6, 4, np.nan])
    w = c22.thirds(np.arange(11), score, 11)
    assert set(np.where(w > 0)[0]) == {2, 6, 4}  # highest value: cheapest per dollar
    assert set(np.where(w < 0)[0]) == {7, 1, 5}
    assert np.isclose(w.sum(), 0)
    assert np.isclose(np.abs(w).sum(), 2)
    assert not c22.thirds(np.arange(8), score, 11).any()  # fewer than 9 scored: cash


def test_ranked_keeps_one_perpetual_per_base() -> None:
    syms = ["PEPEUSDT", "1000PEPEUSDT", "LINKUSDT"]
    cols = c22.ranked(syms, np.array([True, True, True]), np.array([1.0, 2.0, 3.0]), np.array([5.0, 9.0, 1.0]))
    assert list(cols) == [1, 2]


def test_books_trade_two_days_after_the_sunday() -> None:
    n, k = 140, 12
    rng = np.random.default_rng(1)
    dates = pd.date_range("2020-01-01", periods=n)
    days = np.array([int(x.strftime("%Y%m%d")) for x in dates])
    syms = [f"T{i}USDT" for i in range(k)]
    pclose = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, (n, k)), axis=0))
    qvol = np.ones((n, k))
    count = np.full((n, k), 3.0)
    act = np.where(np.array([c14.is_sunday(int(d)) for d in days])[:, None], rng.uniform(1, 9, (n, k)), np.nan)
    sup = np.where(np.isfinite(act), 100.0, np.nan)
    w, diag = c22.books(days, syms, pclose, qvol, count, act, sup, np.ones(k))
    first = next(t for t in c22.c14_sundays(days) if t >= 89)  # 90 days of candles needed
    assert not w[: first + 2].any()
    assert w[first + 2].any()
    assert np.allclose(w[first + 2], w[first + 8])
    assert diag["n_ranked"][first] == k
    # changing data after the Sunday leaves that week's book unchanged
    act2 = act.copy()
    act2[first + 1 :] = np.where(np.isfinite(act2[first + 1 :]), 1.0, np.nan)
    w2, _ = c22.books(days, syms, pclose, qvol, count, act2, sup, np.ones(k))
    assert np.allclose(w[first + 2 : first + 9], w2[first + 2 : first + 9])


def test_tds_charges_sales_only() -> None:
    w = np.array([[0.0, 0.0], [0.5, -0.5], [0.5, -0.5], [0.0, 0.0]])
    t = c22.tds_lost(w)
    assert np.isclose(t[0], 0.005)  # opening the short (weights of row 1 traded at row 0's close)
    assert np.isclose(t[1], 0.0)
    assert np.isclose(t[2], 0.005)  # closing the long
