"""Crypto round C21: settings, the funding rebuild, the hysteresis, timing and the cost and P&L arithmetic."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c21


def test_settings() -> None:
    assert c21.TEST == (20230101, 20261130)
    assert (c21.FIT_EARLIEST, c21.FIT_END) == (20200601, 20221231)
    assert abs(0.05 / c21.CRYPTO_N - 0.00135) < 1e-5
    assert c21.HOLDS == (30, 14, 7)
    assert c21.SIDE == 0.0007
    assert abs(c21.ROUND_TRIP / 7 - 0.0004) < 1e-12
    assert (c21.LOOK, c21.MIN_CM_DAYS, c21.MIN_COINS) == (7, 30, 5)


def test_rebuild_weights_and_clamp() -> None:
    t0 = 1_600_000_000_000 // c21.EIGHT_H * c21.EIGHT_H  # a settlement boundary
    t = t0 + np.arange(480) * c21.MIN_MS  # 480 candles in (t0, t0 + 8h]
    p = np.full(480, 0.0002)
    T, f = c21.rebuild(t, p)
    assert list(T) == [t0 + c21.EIGHT_H]
    assert abs(f[0] - 0.0002 - (0.0001 - 0.0002)) < 1e-15  # within the clamp: F = I
    T, f = c21.rebuild(t, np.full(480, 0.003))
    assert abs(f[0] - (0.003 - 0.0005)) < 1e-15  # clamp binds
    ramp = np.r_[np.zeros(240), np.full(240, 0.002)]  # later samples weigh more
    _, f = c21.rebuild(t, ramp)
    w = np.arange(1, 481)
    pm = (w * ramp).sum() / w.sum()
    assert pm > 0.001
    assert abs(f[0] - (pm + max(-0.0005, min(0.0005, 0.0001 - pm)))) < 1e-15
    _, f = c21.rebuild(t[:200], p[:200])
    assert len(f) == 0  # too few samples


def test_hysteresis() -> None:
    T = 1.0
    s = np.array([[0.5], [1.2], [0.8], [0.4], [1.5], [-1.1], [-0.6], [-0.6]])
    ok = np.ones_like(s, dtype=bool)
    ok[7] = False
    pos = c21.positions(s, ok, T)[:, 0]
    assert list(pos) == [0, 1, 1, 0, 1, -1, -1, 0]


def test_weights_lag_two_days_and_equal_legs() -> None:
    pos = np.zeros((5, 2))
    pos[0] = [1, -1]
    pos[1] = [1, 0]
    wu, wc = c21.leg_weights(pos)
    assert np.allclose(wc[2], [0.25, -0.25])
    assert np.allclose(wu[2], [-0.25, 0.25])
    assert np.allclose(wc[3], [0.5, 0.0])
    assert np.allclose(wc[:2], 0)


def test_book_pnl_costs_and_tds() -> None:
    n = 4
    p = {"um_close": np.array([[100.0], [100.0], [110.0], [110.0]]),
         "cm_close": np.array([[100.0], [100.0], [111.0], [111.0]]),
         "um_paid": np.full((n, 1), 0.001), "cm_paid": np.full((n, 1), 0.0002)}  # fmt: skip
    wu = np.array([[0.0], [-0.5], [-0.5], [0.0]])
    wc = -wu
    b = c21.book(p, wu, wc)
    # day 2: price 0.5 x (0.11 - 0.10) = 0.005; funding 0.5 x (0.001 - 0.0002) = 0.0004
    assert abs(b["price"][2] - 0.005) < 1e-12
    assert abs(b["fund"][2] - 0.0004) < 1e-12
    # day 0: enter both legs (0.5 each); day 2: exit both legs plus drift 0.5 x 0.10 and 0.5 x 0.11
    assert abs(b["gross"][0] - b["net"][0] - 1.0 * c21.SIDE) < 1e-12
    assert abs(b["gross"][2] - b["net"][2] - (1.0 + 0.05 + 0.055) * c21.SIDE) < 1e-12
    # sales: day 0 the short USDT leg is a sale (0.5); day 2 exit of the long CM leg (0.5) and the CM gain swept (0.055)
    assert abs(b["tds"][0] - 0.5 * c21.TDS) < 1e-12
    assert abs(b["tds"][2] - (0.5 + 0.055) * c21.TDS) < 1e-12
