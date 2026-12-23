"""Crypto round C15: the 7-day funding mean, the trailing percentile and the signal look only backwards."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c1
import c12
import c15


def test_mean7_needs_a_full_week_and_fifteen_rates() -> None:
    known = np.full(10, 3.0)
    count = np.full(10, 3.0)
    f = c15.mean7(known, count)
    assert np.isnan(f[:6]).all()
    assert np.allclose(f[6:], 1.0)
    count2 = count.copy()
    count2[3:5] = 0.0  # 15 rates in days 0..6 still enough, 13 in 2..8 is not
    known2 = np.where(count2 > 0, known, 0.0)
    f2 = c15.mean7(known2, count2)
    assert np.isclose(f2[6], 15.0 / 15.0)
    count3 = count.copy()
    count3[3:6] = 0.0
    assert np.isnan(c15.mean7(np.where(count3 > 0, known, 0.0), count3)[6])


def test_threshold_uses_trailing_window_and_minimum_history() -> None:
    f = np.arange(500, dtype=float)
    q = c15.threshold(f, 90)
    assert np.isnan(q[:89]).all()
    assert np.isclose(q[89], np.percentile(f[:90], 90))
    assert np.isclose(q[400], np.percentile(f[36:401], 90))


def test_signal_only_past_and_strictly_below() -> None:
    rng = np.random.default_rng(3)
    f = rng.normal(0, 1, 600)
    a = c15.fsignal(f, 80)
    g = f.copy()
    g[400:] = rng.normal(5, 1, 200)
    b = c15.fsignal(g, 80)
    assert np.array_equal(np.nan_to_num(a[:400], nan=-1), np.nan_to_num(b[:400], nan=-1))
    flat = np.ones(200)
    assert (np.nan_to_num(c15.fsignal(flat, 80)) == 0).all()  # F equal to its percentile means cash


def test_on_dates_and_lag() -> None:
    fdays = np.array([20200101, 20200102, 20200103, 20200104])
    sig = np.array([np.nan, 1.0, 0.0, 1.0])
    dates = np.array([20191231, 20200101, 20200102, 20200103, 20200104, 20200105])
    s = c15.on_dates(fdays, sig, dates)
    assert np.isnan(s[[0, 1, 5]]).all()
    assert list(c1.position(s)) == [0, 0, 0, 0, 1, 0]


def test_funding_timing_into_known() -> None:
    days = np.array([20200101, 20200102])
    base = 1577836800000
    t = np.array([base + 8 * 3600_000, base + 86_400_000])  # second one at 00:00 on 2 January
    _, known, count = c12.funding_arrays(days, ["BTCUSDT"], np.array(["BTCUSDT"] * 2), t, np.array([1.0, 2.0]))
    assert known[:, 0].tolist() == [1.0, 2.0]
    assert count[:, 0].tolist() == [1.0, 1.0]
