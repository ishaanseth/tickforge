"""Crypto round C18: hourly open interest, z-scores and trades use only what was published before the purchase."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import binance_metrics as bm
import c18


def test_hourly_open_interest_is_the_latest_row_before_the_hour() -> None:
    text = (
        "create_time,symbol,sum_open_interest,sum_open_interest_value\n"
        "2023-03-01 00:45:00,BTCUSDT,9.0,1\n"
        "2023-03-01 00:55:00,BTCUSDT,10.0,1\n"
        "2023-03-01 01:05:00,BTCUSDT,11.0,1\n"
        "2023-03-01 02:00:00,BTCUSDT,12.0,1\n"
        "2023-03-01 01:55:00,BTCUSDT,13.0,1\n"
        "2023-03-01 02:50:00,BTCUSDT,14.0,1\n"
        "2023-03-01 03:55:00,BTCUSDT,0,1\n"
    )
    h = bm.hour_of(20230301)
    got = bm.to_hours(bm.parse_metrics(text))
    assert got == {h + 1: 10.0, h + 2: 12.0}  # 02:50 is ten minutes old at 03:00, and a zero is missing


def test_move_z_ignores_later_data_and_the_move_itself() -> None:
    rng = np.random.default_rng(1)
    x = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 1500)))
    z = c18.move_z(x)
    y = x.copy()
    y[1200:] *= 3.0
    assert np.array_equal(z[:1200], c18.move_z(y)[:1200], equal_nan=True)
    mv = np.log(x[4:] / x[:-4])  # mv[i] is the move at hour i + 4
    assert z[1000] == pytest.approx(mv[996] / mv[996 - 4 - 719 : 996 - 3].std(ddof=1))
    assert np.isnan(z[:600]).all()


def flat(n: int = 200) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    return np.arange(100.0, 100.0 + n), np.zeros(n), np.full(n, 50.0), np.full(n, 0.5)


def test_trade_timing_overlap_and_funding() -> None:
    close, fund, btc, size = flat()
    hits = np.zeros(200, dtype=bool)
    hits[[10, 20, 34, 35, 190]] = True
    fund[[11, 12, 35]] = [0.5, 0.01, 0.02]
    tr = c18.simulate(hits, close, fund, btc, size, 0, 24)
    # read at 10, bought at 11, sold at 35; 20 and 34 fall inside; 35 counts again; 190 runs past the data
    assert [(t.signal, t.entry, t.exit) for t in tr] == [(10, 11, 35), (35, 36, 60)]
    assert tr[0].price == pytest.approx(135 / 111 - 1)
    assert tr[0].fund == pytest.approx(0.03)  # the settlement at the hour of purchase is not paid, the sale's is


def test_delisted_contract_is_sold_at_its_last_close() -> None:
    close, fund, btc, size = flat()
    close[21:] = np.nan
    close[20] = 1.0
    hits = np.zeros(200, dtype=bool)
    hits[[10, 19, 20]] = True
    tr = c18.simulate(hits, close, fund, btc, size, 0, 24)
    assert [(t.entry, t.exit) for t in tr] == [(11, 20)]
    assert tr[0].price == pytest.approx(1 / 111 - 1)


def test_book_adds_up_to_the_trades() -> None:
    close, fund, btc, size = flat()
    fund[30] = 0.01
    hits = np.zeros(200, dtype=bool)
    hits[[10, 60]] = True
    tr = c18.simulate(hits, close, fund, btc, size, 0, 24)
    b = c18.book(tr, {0: close}, {0: fund}, 200)
    assert b.sum() == pytest.approx(sum(t.size * t.net() for t in tr))
    assert b[11] == pytest.approx(-0.5 * c18.SIDE)
    assert (b[:11] == 0).all()
    d, r = c18.to_days(np.r_[0.0, np.ones(48)], bm.hour_of(20230301))
    assert d.tolist() == [20230301, 20230302]
    assert r.tolist() == [24.0, 24.0]


def test_universe_uses_the_day_before() -> None:
    n = 140
    days = np.array([int((np.datetime64("2022-01-01") + i).astype(str).replace("-", "")) for i in range(n)])
    syms = ["AAAUSDT", "BBBUSDT", "CCCUSDT"]
    pclose = np.cumsum(np.ones((n, 3)), axis=0) + 10
    vol = np.tile([3.0, 2.0, 1.0], (n, 1))
    start = {"AAAUSDT": 20220101, "BBBUSDT": 20220415}
    u = c18.universe(days, syms, pclose, vol, start)
    assert u[20220401] == [0]  # 90 candles by 31 March; BBB's metrics have not started, CCC has none
    assert u[20220515] == [0]
    assert u[20220516] == [0, 1]
    vol[120:, 0] = 0.0
    pclose[120, 0] = np.nan
    v = c18.universe(days, syms, pclose, vol, start)
    assert all(v[d] == u[d] for d in u if d <= int(days[120]))


def test_gap_sign() -> None:
    def t(day: int, price: float) -> c18.Trade:
        return c18.Trade(0, day * 24, day * 24 + 1, day * 24 + 25, 1.0, price, 0.0, 0.0)

    g = c18.gap([t(1, 0.02), t(2, 0.04)], [t(1, 0.01), t(3, 0.01)])
    assert g["gap"] == pytest.approx(0.02)
    assert g["t_by_day"] > 0
