"""Crypto round C20: windows and bar, which quarterly is used, the signal and both legs' profit."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c19
import c20


def test_windows_bar_and_costs() -> None:
    assert c20.FIT == (20200601, 20221231)
    assert c20.TEST == (20230101, 20261130)
    assert abs(0.05 / c20.CRYPTO_N - 0.00135) < 1e-5
    assert c20.GRID == (0.0, 0.05, 0.10)
    assert c20.FUT_SIDE == 0.0007


def _days(start: str, n: int) -> np.ndarray:
    return np.array([int(x.strftime("%Y%m%d")) for x in pd.date_range(start, periods=n)], dtype=np.int64)


def test_usdt_quarterly_preferred_where_listed() -> None:
    mk = c19.Market(_days("2021-01-01", 10))
    one = np.ones(10)
    mk.daily = {"BTCUSD_210326": one, "BTCUSDT_210326": one, "BTCUSD_201225": one, "ETHUSD_210326": one}
    ch = c20.chosen(mk)
    assert sorted(ch["BTC"]) == ["BTCUSDT_210326", "BTCUSD_201225"]
    assert ch["ETH"] == ["ETHUSD_210326"]
    assert c20.is_um("BTCUSDT_210326")
    assert not c20.is_um("BTCUSD_210326")


def _perps(n: int, close: float = 100.0, paid: float = 0.0, trail: float = 0.0) -> c20.Perps:
    k = len(c20.COINS)
    return c20.Perps(np.full((n, k), close), np.full((n, k), paid), np.full((n, k), trail), np.full(k, -100))


def test_signal_is_premium_over_perpetual_less_trailing_funding() -> None:
    mk = c19.Market(_days("2021-01-01", 100))
    mk.daily = {"BTCUSDT_210326": np.full(100, 102.0)}
    pp = _perps(100, trail=0.04)
    sl = c19.Slot("BTC", "BTCUSDT_210326", 20210326, 0, 1, 83, 1)
    d = c19.days_left(mk, 0, 20210326)
    assert abs(c20.signal(mk, pp, sl) - (0.02 * 365 / d - 0.04)) < 1e-12


def test_legs_usdt_and_inverse() -> None:
    n = 20
    mk = c19.Market(_days("2021-03-01", n))
    f = np.linspace(105.0, 120.0, n)
    mk.daily = {"BTCUSDT_210326": f, "BTCUSD_210326": f, "IDX_BTCUSD": np.linspace(100.0, 119.0, n)}
    pp = _perps(n, paid=0.001)
    pp.close[:, 0] = np.linspace(100.0, 119.5, n)
    sl = c19.Slot("BTC", "BTCUSDT_210326", 20210326, 0, 1, 10, 1)
    lg = c20.legs(mk, pp, sl)
    assert lg is not None
    perp, fund, q = lg
    p = pp.close[:, 0]
    assert abs(perp[-1] - (p[10] / p[1] - 1)) < 1e-12
    assert abs(fund[-1] - sum(0.001 * p[j - 1] / p[1] for j in range(2, 11))) < 1e-12
    assert fund[0] == 0.0
    assert abs(q[-1] - (1 - f[10] / f[1])) < 1e-12
    sl2 = c19.Slot("BTC", "BTCUSD_210326", 20210326, 0, 1, 10, 1)
    lg2 = c20.legs(mk, pp, sl2)
    assert lg2 is not None
    i = mk.daily["IDX_BTCUSD"]
    assert abs(lg2[2][-1] - i[10] * (1 / f[10] - 1 / f[1])) < 1e-12
    # with the future at the index (settlement), the inverse short equals a linear short of 1 / F0 coins
    assert abs(i[10] * (1 / i[10] - 1 / f[1]) - (1 - i[10] / f[1])) < 1e-12


def test_positions_close_the_day_before_delivery_and_skip_below_hurdle() -> None:
    n = 200
    mk = c19.Market(_days("2021-01-01", n))
    q = np.full(n, np.nan)
    q[0:] = 101.0
    mk.daily = {"BTCUSDT_210625": q, "IDX_BTCUSD": np.full(n, 100.0)}
    pp = _perps(n, trail=0.0)
    pp.close[:, 0] = 100.0
    pos = c20.positions(mk, pp, 0.0, only="BTC")
    assert len(pos) == 1
    sl = pos[0].slot
    assert (sl.t, sl.e, sl.x) == (4, 5, mk.row(20210625) - 1)
    assert c20.positions(mk, pp, 0.10, only="BTC") == []  # 1% over about 172 days is about 2.1% a year
