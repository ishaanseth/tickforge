"""Crypto round C17: signal timing, z-scores, signs from fit days only, books that look only backwards."""

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c17


def _fake(n: int, k: int, seed: int = 5) -> tuple[Any, ...]:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n)
    days = np.array([int(x.strftime("%Y%m%d")) for x in dates])
    pclose = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, k)), axis=0))
    qvol = rng.uniform(1, 2, (n, k)) * np.arange(1, k + 1)
    known = rng.normal(0.0003, 0.0003, (n, k)) * 3
    count = np.full((n, k), 3.0)
    syms = [f"C{i}USDT" for i in range(k)]
    return days, syms, pclose, qvol, known, count


def test_eligibility_needs_history_and_excludes_stables() -> None:
    _, _, pclose, _, _, _ = _fake(120, 2)
    pclose[:70, 1] = np.nan
    ok = c17.eligible(["AUSDT", "BUSDT"], pclose)
    assert not ok[88, 0]
    assert ok[89, 0]
    assert not ok[:, 1].any()
    assert not c17.eligible(["USDCUSDT"], pclose[:, :1]).any()


def test_signal_definitions_and_timing() -> None:
    n = 120
    _, _, pclose, qvol, known, count = _fake(n, 1)
    fund, mom, ret7, vol, shock = c17.signals(pclose, qvol, known, count)
    t = 100
    assert np.isclose(fund[t, 0], known[t - 6 : t + 1, 0].sum() / 7)
    assert np.isclose(mom[t, 0], pclose[t - 1, 0] / pclose[t - 31, 0] - 1)
    assert np.isclose(ret7[t, 0], pclose[t, 0] / pclose[t - 7, 0] - 1)
    lr = np.diff(np.log(pclose[t - 30 : t + 1, 0]))
    assert np.isclose(vol[t, 0], lr.std(ddof=1))
    assert np.isclose(shock[t, 0], qvol[t - 6 : t + 1, 0].mean() / np.median(qvol[t - 66 : t - 6, 0]))
    count2 = count.copy()
    count2[t - 3, 0] = 0.0
    count2[t - 2, 0] = 0.0
    count2[t - 1, 0] = 0.0
    assert np.isnan(c17.signals(pclose, qvol, known, count2)[0][t, 0])  # 12 settlements: missing, not zero
    # nothing after t changes the signals at t
    p2, q2, k2 = pclose.copy(), qvol.copy(), known.copy()
    p2[t + 1 :] *= 3
    q2[t + 1 :] *= 5
    k2[t + 1 :] += 1
    for a, b in zip(c17.signals(pclose, qvol, known, count), c17.signals(p2, q2, k2, count), strict=True):
        assert np.allclose(a[: t + 1], b[: t + 1], equal_nan=True)


def test_zscore_and_pick() -> None:
    z = c17.zscore(np.array([1.0, 2, 3]))
    assert np.isclose(z.mean(), 0)
    assert np.isclose(z.std(), 1)
    assert not c17.zscore(np.ones(4)).any()
    c = np.arange(25)
    score = np.arange(25, dtype=float)
    w = c17.pick(c, score, 30)
    assert set(np.where(w > 0)[0]) == set(range(15, 25))
    assert set(np.where(w < 0)[0]) == set(range(10))
    assert np.isclose(w.sum(), 0)
    assert np.isclose(np.abs(w).sum(), 2)
    assert not c17.pick(np.arange(19), score[:19], 30).any()  # fewer than 20 scored coins: cash


def test_signs_use_fit_days_only() -> None:
    days = np.array([20200530, 20200531, 20200601, 20200602, 20221230, 20221231, 20230101])
    r1 = np.zeros((7, 5))
    r1[:, 0] = [-9, -9, 0.1, 0.1, 0.1, 9, 9]  # only days 20200601 .. 20221230 are fit signal days
    r1[:, 1] = [9, 9, -0.1, -0.1, -0.1, -9, -9]
    sgn, mean = c17.signs_from(r1, days)
    assert sgn[0] == 1
    assert sgn[1] == -1
    assert sgn[2] == 1
    assert np.isclose(mean[0], 0.1)


def test_books_use_only_the_past_and_start_two_days_later() -> None:
    n, k = 240, 30
    _, syms, pclose, qvol, known, count = _fake(n, k)
    sig = c17.signals(pclose, qvol, known, count)
    sc, _ = c17.scored_coins(syms, pclose, qvol, sig)
    sgn = np.array([1.0, -1, 1, -1, 1])
    ens, single = c17.books(sc, sig, sgn, k)
    first = int(np.argmax(np.abs(ens).sum(axis=1) > 0))
    assert first == 89 + 2  # first eligible close (90th candle) at index 89, held from two days later
    t = 180
    p2, q2, k2 = pclose.copy(), qvol.copy(), known.copy()
    p2[t + 1 :] = p2[t + 1 :] * np.random.default_rng(9).uniform(0.5, 2, (n - t - 1, k))
    q2[t + 1 :] *= 7
    k2[t + 1 :] = -k2[t + 1 :]
    sig2 = c17.signals(p2, q2, k2, count)
    sc2, _ = c17.scored_coins(syms, p2, q2, sig2)
    ens2, single2 = c17.books(sc2, sig2, sgn, k)
    assert np.array_equal(ens[: t + 3], ens2[: t + 3])  # the book held over t + 2 was read at t's close
    assert np.array_equal(single[:, : t + 3], single2[:, : t + 3])
    assert np.allclose(np.abs(ens[100:]).sum(axis=1), 2)
    assert np.allclose(ens[100:].sum(axis=1), 0)


def test_ensemble_is_mean_of_signed_z() -> None:
    n, k = 200, 25
    _, syms, pclose, qvol, known, count = _fake(n, k, seed=11)
    sig = c17.signals(pclose, qvol, known, count)
    sc, _ = c17.scored_coins(syms, pclose, qvol, sig)
    sgn = np.array([-1.0, 1, 1, -1, -1])
    ens, single = c17.books(sc, sig, sgn, k)
    t = 150
    c = sc[t]
    score = np.mean([sgn[i] * c17.zscore(sig[i][t, c]) for i in range(5)], axis=0)
    top = set(c[np.argsort(-score)[:10]])
    assert set(np.where(ens[t + 2] > 0)[0]) == top
    top_vol = set(c[np.argsort(sig[3][t, c])[:10]])  # vol sign -1: long the lowest volatility
    assert set(np.where(single[3, t + 2] > 0)[0]) == top_vol


def test_pnl_signs() -> None:
    import c14

    price = np.array([[0.0, 0.0], [0.10, -0.05]])
    fund = np.array([[0.0, 0.0], [0.001, 0.002]])
    w = np.array([[0.0, 0.0], [0.1, -0.1]])
    r = c14.daily(price, fund, w, gross=True)
    assert np.isclose(r[1], 0.1 * (0.10 - 0.001) - 0.1 * (-0.05 - 0.002))
