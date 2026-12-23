"""Crypto rounds C6 to C8: leveraged tokens and stablecoins are left out; books look only backwards."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c6


def test_exclusions() -> None:
    syms = ["BTCUSDT", "BTCUPUSDT", "ETHDOWNUSDT", "ETHUSDT", "JUPUSDT", "USDCUSDT", "EURUSDT"]
    assert list(c6.excluded(syms)) == [False, True, True, False, False, True, True]


def test_books_use_only_the_past_and_start_two_days_later() -> None:
    rng = np.random.default_rng(3)
    n, k = 200, 8
    dates = pd.date_range("2020-01-01", periods=n)
    days = np.array([int(x.strftime("%Y%m%d")) for x in dates])
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, k)), axis=0))
    qvol = rng.uniform(1, 2, (n, k))
    syms = [f"C{i}USDT" for i in range(k)]
    a = c6.books(days, syms, close, qvol)
    later = close.copy()
    later[150:] *= rng.uniform(0.5, 2, (n - 150, k))
    b = c6.books(days, syms, later, qvol)
    for idea in c6.IDEAS:
        assert np.array_equal(a[idea][:152], b[idea][:152])
        held = np.where(a[idea].any(axis=1))[0]
        # the first Sunday on which every coin has 90 days of candles
        first_sunday = next(t for t in range(c6.MIN_DAYS - 1, n) if dates[t].weekday() == 6)
        assert held[0] == first_sunday + 2
