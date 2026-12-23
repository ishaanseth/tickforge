"""Crypto round C9: a listing is bought two days after its first candle and held for the set days."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c9


def test_weights_start_two_days_after_listing() -> None:
    close = np.full((12, 2), np.nan)
    close[:, 0] = 1.0  # trading from the first day: not a listing
    close[3:, 1] = 2.0  # first candle on row 3
    w = c9.weights(np.arange(12), ["AAAUSDT", "BBBUSDT"], close, 4)
    assert (w[:, 0] == 0).all()
    assert list(np.where(w[:, 1] > 0)[0]) == [5, 6, 7, 8]
