"""Crypto round C16: listing days, exclusions, the shared short book and its timing look only backwards."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c14
import c16

SYMS = ["BTCUSDT", "AAAUSDT", "BBBUSDT", "USDCUSDT", "CCCUSDT", "1000CCCUSDT", "1000DDDUSDT", "EEEUSDT"]


def panel(n: int = 40) -> np.ndarray:
    p = np.full((n, len(SYMS)), np.nan)
    p[:, 0] = 100.0  # BTC from the first day
    p[:, 1] = 1.0  # AAA on the first day: not datable
    p[5:, 2] = 2.0  # BBB lists on row 5
    p[6:, 3] = 1.0  # stablecoin
    p[8:, 4] = 3.0  # CCC lists on row 8
    p[12:, 5] = 4.0  # 1000CCC after CCC: a rename by scale
    p[9:, 6] = 5.0  # 1000DDD with no DDD contract: a new perpetual
    p[20, 7] = 6.0  # EEE lists on row 20 but has no close on row 21: skipped
    p[22:, 7] = 6.0
    return p


def test_events_and_exclusions() -> None:
    p = panel()
    evs = c16.events(SYMS, p)
    assert evs == [(2, 5), (4, 8), (6, 9)]
    assert list(np.where(c16.renamed(SYMS, c16.first_close(p)))[0]) == [5]


def test_book_timing_sharing_and_drop_out() -> None:
    p = panel()
    p[14:, 2] = np.nan  # BBB stops trading after row 13
    evs = c16.events(SYMS, p)
    w = c16.books(SYMS, p, evs, 10)
    assert (w[:7] == 0).all()  # BBB listed row 5: traded at row 6's close, held from row 7
    assert np.allclose(w[7], [1, 0, -1, 0, 0, 0, 0, 0])
    assert np.allclose(w[10], [1, 0, -1 / 2, 0, -1 / 2, 0, 0, 0])  # CCC from row 10
    assert np.allclose(w[11], [1, 0, -1 / 3, 0, -1 / 3, 0, -1 / 3, 0])  # 1000DDD from row 11
    assert np.allclose(w[14], w[11])  # BBB had a close on row 13, so still held over row 14
    assert np.allclose(w[15], [1, 0, 0, 0, -1 / 2, 0, -1 / 2, 0])  # no close on row 14: out from row 15
    assert np.allclose(w[19], w[15])  # CCC held rows 10..19 (10 days)
    assert np.allclose(w[20], [1, 0, 0, 0, 0, 0, -1, 0])  # 1000DDD held rows 11..20
    assert (w[21:, :] == 0).all()  # EEE skipped: no close the day after listing
    assert np.allclose(w[w[:, 0] > 0, 1:].sum(axis=1), -1.0)


def test_point_in_time() -> None:
    p = panel()
    w = c16.books(SYMS, p, c16.events(SYMS, p), 30)
    q = p.copy()
    q[14:, 2] = np.nan  # change data from row 14 on
    q[14:, 0] = 50.0
    v = c16.books(SYMS, q, c16.events(SYMS, q), 30)
    assert np.array_equal(w[:15], v[:15])  # weights up to row 14 use closes up to row 13 only


def test_short_receives_positive_funding_and_costs() -> None:
    price = np.zeros((3, 2))
    fund = np.full((3, 2), 0.001)
    w = np.array([[0.0, 0.0], [1.0, -1.0], [1.0, -1.0]])
    g = c14.daily(price, fund, w, gross=True)
    assert np.allclose(g, [0.0, 0.0, 0.0])  # Bitcoin long pays what the short receives
    w2 = np.array([[0.0, 0.0], [0.0, -1.0], [0.0, -1.0]])
    assert np.allclose(c14.daily(price, fund, w2, gross=True), [0.0, 0.001, 0.001])
    net = c14.daily(price, fund, w2)
    assert np.isclose(net[0], -0.0007)  # entering is charged on the trade day's return


def test_weekend_quiet() -> None:
    days = np.array([20240101 + i for i in range(28)])  # January 2024: Mondays 1, 8, 15, 22
    v = np.ones((28, 2))
    wkend = np.isin(days % 100, [6, 7, 13, 14, 20, 21, 27, 28])
    v[wkend, 1] = 0.1
    assert list(c16.weekend_quiet(days, v)) == [False, True]
