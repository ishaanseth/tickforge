"""Crypto round C14: eligibility, the funding signal's timing, books that look only backwards, and the P&L signs."""

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c14


def _fake(n: int, k: int, seed: int = 3) -> tuple[Any, ...]:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n)
    days = np.array([int(x.strftime("%Y%m%d")) for x in dates])
    pclose = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, k)), axis=0))
    qvol = rng.uniform(1, 2, (n, k))
    known = rng.normal(0.0003, 0.0003, (n, k)) * 3
    count = np.full((n, k), 3.0)
    syms = [f"C{i}USDT" for i in range(k)]
    return dates, days, syms, pclose, qvol, known, count


def test_eligibility_needs_history_and_settlements() -> None:
    n, k = 120, 3
    _, _, _, pclose, _, _, count = _fake(n, k)
    count[:, 1] = 1.0  # 7 settlements a week: too few
    pclose[: n - 50, 2] = np.nan  # only 50 days of candles
    ok = c14.eligible(["AUSDT", "BUSDT", "CUSDT"], pclose, count)
    assert not ok[88, 0]
    assert ok[89, 0]  # the 90th candle makes it eligible
    assert not ok[:, 1].any()
    assert not ok[:, 2].any()
    assert not c14.eligible(["USDCUSDT"], pclose[:, :1], count[:, :1]).any()


def test_signal_is_mean_per_day_of_known_rates() -> None:
    known = np.arange(10, dtype=float).reshape(-1, 1)
    sig = c14.signal(known)
    assert np.isnan(sig[5, 0])
    assert np.isclose(sig[6, 0], sum(range(7)) / 7)
    assert np.isclose(sig[9, 0], sum(range(3, 10)) / 7)


def test_long_short_picks_extremes() -> None:
    score = np.array([5.0, 1, 9, 3, 7, 2, 8, 0, 6, 4, np.nan])
    w = c14.long_short(np.arange(11), score, 11)
    assert set(np.where(w > 0)[0]) == {7, 1, 5, 3, 9}
    assert set(np.where(w < 0)[0]) == {0, 2, 4, 6, 8}
    assert np.isclose(w.sum(), 0)
    assert np.isclose(np.abs(w).sum(), 2)
    assert not c14.long_short(np.arange(9), score, 11).any()  # fewer than 10 scored coins: cash


def test_books_use_only_the_past_and_start_two_days_later() -> None:
    n, k = 220, 14
    dates, days, syms, pclose, qvol, known, count = _fake(n, k)
    a, rho_a = c14.books(days, syms, pclose, qvol, known, count)
    rng = np.random.default_rng(1)
    p2, k2, q2 = pclose.copy(), known.copy(), qvol.copy()
    p2[150:] *= rng.uniform(0.5, 2, (n - 150, k))
    k2[150:] = rng.normal(0, 0.01, (n - 150, k))
    q2[150:] = rng.uniform(1, 2, (n - 150, k))
    b, rho_b = c14.books(days, syms, p2, q2, k2, count)
    assert np.allclose(rho_a[:150], rho_b[:150], equal_nan=True)
    for name in a:
        assert np.array_equal(a[name][:152], b[name][:152])  # the book read at day 149 is held over day 151
        held = np.where(a[name].any(axis=1))[0]
        assert held[0] >= c14.MIN_DAYS - 1 + 2
        assert np.allclose(a[name][held].sum(axis=1), 0.0)
    wk = a["funding_weekly"]
    change = np.where(np.abs(np.diff(wk, axis=0)).sum(axis=1) > 0)[0] + 1
    assert all(dates[i - 2].weekday() == 6 for i in change)  # weekly books change only two days after a Sunday


def test_funding_book_is_long_low_funding() -> None:
    n, k = 100, 12
    _, days, syms, pclose, qvol, known, count = _fake(n, k)
    known[:] = np.arange(k) * 1e-4  # coin j's funding rises with j
    w, _ = c14.books(days, syms, pclose, qvol, known, count)
    row = w["funding_daily"][95]
    assert set(np.where(row > 0)[0]) == set(range(5))
    assert set(np.where(row < 0)[0]) == set(range(7, 12))


def test_pnl_signs_and_costs() -> None:
    price = np.array([[100.0, 100], [110, 110], [121, 99], [121, 99]])
    paid = np.full((4, 2), 0.001)
    rp, fund = c14.legs(price, paid)
    w = np.array([[0.0, 0], [0, 0], [1, -1], [0, 0]])
    gross = c14.daily(rp, fund, w, gross=True)
    # day 2: long +10% and pays 0.1% funding; short gains 10% and receives 0.1%
    assert np.allclose(gross, [0, 0, 0.1 - 0.001 + 0.1 + 0.001, 0])
    net = c14.daily(rp, fund, w)
    # costs fall on the trade day, the close before the new weight starts earning
    assert np.allclose(net, gross - np.array([0, 2, 2, 0]) * c14.PERP_SIDE)


def test_after_tax_takes_30pct_of_gains_only() -> None:
    assert np.allclose(c14.after_tax(np.array([0.1, -0.05])), [0.07, -0.05])
