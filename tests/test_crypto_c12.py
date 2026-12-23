"""Crypto round C12 and its downloader: parsing, funding timing, books that look only backwards, and the P&L sign."""

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import binance_um
import c12


def test_parsers_skip_headers_and_read_microseconds() -> None:
    f = "calc_time,funding_interval_hours,last_funding_rate\n1577836800000,8,0.0001\n1735689600000123,8,-0.0002\n"
    assert binance_um.parse_funding(f) == [(1577836800000, 0.0001), (1735689600000, -0.0002)]
    k = "open_time,open,high,low,close,volume,close_time,quote_volume,count\n"
    k += "1577836800000,1,2,0.5,1.5,10,1577923199999,15.5,3\n1735689600000000,1,2,0.5,2.5,10,0,25.5,3\n"
    assert binance_um.parse_klines(k) == [(20200101, 1.5, 15.5), (20250101, 2.5, 25.5)]
    assert binance_um.good_symbol("BTCUSDT")
    assert not binance_um.good_symbol("BTCUSDT_230331")


def test_spot_pair_handles_scaled_contracts() -> None:
    spot = {"BTCUSDT", "PEPEUSDT"}
    assert c12.spot_pair("BTCUSDT", spot) == "BTCUSDT"
    assert c12.spot_pair("1000PEPEUSDT", spot) == "PEPEUSDT"
    assert c12.spot_pair("XYZUSDT", spot) is None


def test_funding_timing() -> None:
    days = np.array([20200101, 20200102, 20200103])
    base = 1577836800000  # 2020-01-01 00:00 UTC
    times = np.array([base + 8 * 3600_000, base + 86_400_000 + 3, base + 86_400_000 + 8 * 3600_000])
    paid, known, count = c12.funding_arrays(days, ["AUSDT"], np.array(["AUSDT"] * 3), times, np.array([1.0, 2, 4]))
    # the 00:00 settlement on 2 January is paid to a position held over 1 January's return ...
    assert paid[:, 0].tolist() == [3.0, 4.0, 0.0]
    # ... but is known only after 2 January 00:00, i.e. it counts in 2 January's trailing sum
    assert known[:, 0].tolist() == [1.0, 6.0, 0.0]
    assert count[:, 0].tolist() == [1, 2, 0]


def _fake(n: int, k: int, seed: int = 5) -> tuple[Any, ...]:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n)
    days = np.array([int(x.strftime("%Y%m%d")) for x in dates])
    pclose = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, k)), axis=0))
    sclose = pclose * (1 + rng.normal(0, 0.001, (n, k)))
    qvol = rng.uniform(1, 2, (n, k))
    known = rng.normal(0.0003, 0.0003, (n, k)) * 3
    syms = ["BTCUSDT"] + [f"C{i}USDT" for i in range(1, k)]
    return dates, days, syms, pclose, qvol, sclose, known


def test_books_use_only_the_past_and_start_two_days_later() -> None:
    n, k = 220, 8
    dates, days, syms, pclose, qvol, sclose, known = _fake(n, k)
    a = c12.books(days, syms, pclose, qvol, sclose, known)
    rng = np.random.default_rng(1)
    p2, s2, k2 = pclose.copy(), sclose.copy(), known.copy()
    p2[150:] *= rng.uniform(0.5, 2, (n - 150, k))
    s2[150:] *= rng.uniform(0.5, 2, (n - 150, k))
    k2[150:] = rng.normal(0, 0.01, (n - 150, k))
    b = c12.books(days, syms, p2, qvol, s2, k2)
    first_sunday = next(t for t in range(c12.MIN_DAYS - 1, n) if dates[t].weekday() == 6)
    for name in a:
        assert np.array_equal(a[name][:152], b[name][:152])
        held = np.where(a[name].any(axis=1))[0]
        if len(held):
            assert held[0] >= first_sunday + 2
            assert np.allclose(a[name][held].sum(axis=1), 1.0)


def test_short_perp_receives_positive_funding_and_pays_costs() -> None:
    n = 5
    price = np.array([[100.0], [110.0], [99.0], [120.0], [120.0]])
    paid = np.full((n, 1), 0.001)
    basis, fund = c12.legs(price, price.copy(), paid)
    w = np.array([[0.0], [0.0], [1.0], [1.0], [0.0]])
    gross = c12.daily(basis, fund, w, gross=True)
    assert np.allclose(gross, [0, 0, 0.001, 0.001, 0])  # price moves cancel; funding is received
    net = c12.daily(basis, fund, w)
    side = c12.SPOT_SIDE + c12.PERP_SIDE
    assert np.allclose(net, [0, -side, 0.001, 0.001 - side, 0])
