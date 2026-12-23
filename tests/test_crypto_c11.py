"""Crypto round C11: the book holds the alt basket after it beat Bitcoin, Bitcoin otherwise, from t+2 to t+8."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c11


def _setup(alt_growth: float) -> tuple[np.ndarray, list[str], np.ndarray, dict[int, np.ndarray]]:
    n, k = 60, 12
    days = np.arange(n)
    close = np.ones((n, k))
    close[:, 0] = 1.01 ** np.arange(n)  # Bitcoin
    close[:, 1:11] = alt_growth ** np.arange(n)[:, None]
    syms = ["BTCUSDT"] + [f"A{i}USDT" for i in range(11)]
    return days, syms, close, {40: np.arange(1, 11)}


def test_alts_held_after_they_beat_bitcoin() -> None:
    days, syms, close, bk = _setup(1.02)
    w = c11.weights(days, syms, close, bk, 30)
    assert list(np.where(w[:, 1] > 0)[0]) == list(range(42, 49))
    assert np.allclose(w[42:49, 1:11], 0.1)
    assert (w[:, 0] == 0).all()


def test_bitcoin_held_when_alts_lag() -> None:
    days, syms, close, bk = _setup(1.0)
    w = c11.weights(days, syms, close, bk, 30)
    assert list(np.where(w[:, 0] > 0)[0]) == list(range(42, 49))
    assert (w[:, 1:] == 0).all()


def test_too_few_alts_holds_bitcoin() -> None:
    days, syms, close, _ = _setup(1.02)
    w = c11.weights(days, syms, close, {40: np.arange(1, 6)}, None)
    assert (w[42:49, 0] == 1).all()
    assert (w[:, 1:] == 0).all()


def test_baskets_leave_out_bitcoin_and_young_coins() -> None:
    n = 120
    days = np.array([int(x.strftime("%Y%m%d")) for x in pd.date_range("2019-01-01", periods=n)])
    close = np.ones((n, 13)) * np.linspace(1, 2, n)[:, None]
    close[:50, 12] = np.nan  # too young
    qvol = np.tile(np.arange(13, dtype=float) + 1, (n, 1))
    syms = ["BTCUSDT"] + [f"A{i}USDT" for i in range(12)]
    bk = c11.baskets(days, syms, close, qvol)
    last = bk[max(bk)]
    assert 0 not in last
    assert 12 not in last
    assert len(last) == 10
