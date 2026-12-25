"""Crypto round C19: windows and bar, the next-quarter tranche rule, the inverse carry's value and the book."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c19


def test_windows_bar_and_costs() -> None:
    assert c19.FIT == (20200601, 20221231)
    assert c19.TEST == (20230101, 20261130)
    assert abs(0.05 / c19.CRYPTO_N - 0.00135) < 1e-5
    assert c19.GRID == (0.0, 0.05, 0.10)
    assert (c19.SPOT_SIDE, c19.FUT_SIDE) == (0.003, 0.0007)
    assert c19.expiry("BTCUSD_201225") == 20201225
    assert c19.expiry("ETHUSDT_230331") == 20230331
    assert c19.coin_of("LINKUSD_210326") == "LINK"
    assert c19.coin_of("BTCUSDT_210326") == "BTC"


def test_parse_skips_header_and_microseconds() -> None:
    text = "open_time,open,high,low,close,volume\n1609459200000,1,2,0.5,1.5,10\n1735689600000000,1,1,1,2.5,3\n"
    assert c19.parse(text) == [(1609459200000, 1.5, 10.0), (1735689600000, 2.5, 3.0)]


def _days(start: str, n: int) -> np.ndarray:
    return np.array([int(x.strftime("%Y%m%d")) for x in pd.date_range(start, periods=n)], dtype=np.int64)


def test_days_left_counts_from_the_close_to_eight_am() -> None:
    mk = c19.Market(_days("2020-12-01", 30))
    # close of 1 Dec is 00:00 on 2 Dec; delivery 08:00 on 25 Dec
    assert abs(c19.days_left(mk, 0, 20201225) - (23 + 8 / 24)) < 1e-12


def _market() -> c19.Market:
    mk = c19.Market(_days("2020-07-01", 200))  # to 16 Jan 2021
    n = len(mk.days)
    a = np.full(n, np.nan)
    a[0:] = 100.0
    b = np.full(n, np.nan)
    b[2:] = 101.0  # BTC Dec contract lists two days later
    later = np.full(n, np.nan)
    later[100:] = 102.0  # a later BTC contract lists on row 100 (after the signal)
    eth = np.full(n, np.nan)
    eth[3:] = 50.0
    xrp = np.full(n, np.nan)
    xrp[6:] = 1.0  # lists after the signal day: fewer than 3 candles by then
    mk.daily = {"BTCUSD_201225": b, "BTCUSD_210326": later, "ETHUSD_201225": eth, "XRPUSD_201225": xrp,
                "BTCUSD_200925": a, "IDX_BTCUSD": np.full(n, 100.0), "IDX_ETHUSD": np.full(n, 50.0)}  # fmt: skip
    return mk


def test_tranche_rule_next_quarter_and_candles() -> None:
    mk = _market()
    tr = c19.tranches(mk, c19.cm_chosen(mk))
    # Sep tranche: lead lists on row 0, signal row 4; BTC's Dec contract was listed by then, so Sep is not next quarter
    assert 20200925 not in tr
    dec = tr[20201225]
    # lead BTCUSD_201225 (row 2): 5th candle on row 6; ETH has 4 candles, XRP 1 (< 3)
    assert [s.coin for s in dec] == ["BTC", "ETH"]
    assert all(s.t == 6 and s.e == 7 and s.k == 2 for s in dec)
    assert dec[0].x == mk.row(20201225)


def test_carry_value_fixes_the_basis_in_coin() -> None:
    mk = c19.Market(_days("2020-12-01", 30))
    n = len(mk.days)
    f = np.linspace(110.0, 100.0, n)
    i = np.linspace(100.0, 80.0, n)
    mk.daily = {"BTCUSD_201225": f, "IDX_BTCUSD": i}
    x = mk.row(20201225)
    mk.hourly = {"IDX_BTCUSD": {c19.settle_hour_ms(20201225): 90.0}}
    sl = c19.Slot("BTC", "BTCUSD_201225", 20201225, 0, 1, x, 1)
    v = c19.carry_path(mk, sl)
    assert v is not None
    f0, i0 = f[1], i[1]
    assert abs(v[0] - 1.0) < 1e-12
    assert abs(v[3] - i[4] * (1 / i0 + 1 / f[4] - 1 / f0)) < 1e-12
    # at settlement: coin plus a coin gain of 1/I0 - 1/F0 per dollar, all at 90; the dollar gain scales with 90 / I0
    assert abs(v[-1] - (90 / i0 + 1 - 90 / f0)) < 1e-12
    assert abs((v[-1] - 1) - 90 / i0 * (1 - i0 / f0)) < 1e-12


def test_book_halves_tranches_and_keeps_cash_slots() -> None:
    sl = c19.Slot("BTC", "S", 20201225, 0, 2, 4, 2)  # one of two slots entered, the other stays in cash
    p = c19.Pos(sl, np.array([1.0, 1.1, 1.1]), 0.0, 0.0, 1.0)
    r = c19.book(6, [p])
    # tranche value 1 -> (1 + 0.5 * 0.1) on row 3; the book gets half of the tranche's return
    assert abs(r[3] - 0.5 * 0.05) < 1e-12
    assert r[2] == 0.0
    assert r[4] == 0.0
    assert r[5] == 0.0
    pc = c19.Pos(sl, np.array([1.0, 1.1, 1.1]), 0.01, 0.01, 1.0)
    rc = c19.book(6, [pc])
    assert abs(rc[2] - 0.5 * (-0.005)) < 1e-12  # entry cost on the entry row, on a half-weight slot
    tx = c19.book(6, [p], tax="tax")
    assert abs(np.prod(1 + 2 * tx) - (1 + 0.5 * 0.1 * 0.7)) < 1e-12  # 30% of the position's gain at exit
