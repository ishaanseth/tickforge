"""Crypto round C10: reversal buys last week's losers, the volume shock buys volume jumps; books look only backwards."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c10


def _panel(n: int = 220, k: int = 8, seed: int = 5) -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n)
    days = np.array([int(x.strftime("%Y%m%d")) for x in dates])
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, k)), axis=0))
    qvol = rng.uniform(1, 2, (n, k))
    return days, [f"C{i}USDT" for i in range(k)], close, qvol


def test_books_use_only_the_past() -> None:
    days, syms, close, qvol = _panel()
    a = c10.books(days, syms, close, qvol)
    rng = np.random.default_rng(9)
    c2, q2 = close.copy(), qvol.copy()
    c2[150:] *= rng.uniform(0.5, 2, (len(days) - 150, close.shape[1]))
    q2[150:] *= rng.uniform(0.1, 10, (len(days) - 150, close.shape[1]))
    b = c10.books(days, syms, c2, q2)
    for idea in c10.IDEAS:
        assert np.array_equal(a[idea][:152], b[idea][:152])
        assert np.allclose(a[idea][a[idea].any(axis=1)].sum(axis=1), 1.0)


def test_picks_losers_and_volume_jumps() -> None:
    days, syms, close, qvol = _panel()
    dates = pd.to_datetime(days.astype(str))
    t = next(i for i in range(150, len(days)) if dates[i].weekday() == 6)
    close[t] = close[t - 7] * np.array([0.5, 0.6, 0.7, 0.8, 0.9, 1.1, 1.2, 1.3])  # C0..C4 lost the most
    qvol[t - 6 : t + 1] *= np.array([1, 1, 1, 5, 6, 7, 8, 9])  # C3..C7 had volume jumps
    w = c10.books(days, syms, close, qvol)
    assert set(np.where(w["reversal"][t + 2] > 0)[0]) == {0, 1, 2, 3, 4}
    assert set(np.where(w["volshock"][t + 2] > 0)[0]) == {3, 4, 5, 6, 7}
