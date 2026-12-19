"""Round 84: timing the Nifty with the variance risk premium."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r84  # noqa: E402


def test_signal_compares_with_the_trailing_median_on_fo_days() -> None:
    vd = np.arange(20300101, 20300101 + 300)
    vrp = np.r_[np.zeros(250), [1.0, -1.0], np.zeros(48)]
    s = r84.signal(np.array([20300101 + 250, 20300101 + 251, 20300101 + 10, 19990101]), vd, vrp)
    assert s[0] == 1.0
    assert s[1] == -1.0
    assert np.isnan(s[2:]).all()
    assert r84.N_TESTS84 == 165
