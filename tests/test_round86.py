"""Round 86: oil and the dollar as leading signs for the Nifty."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r86  # noqa: E402


def test_signal_uses_only_us_closes_dated_before_the_indian_day() -> None:
    ud = np.array([20300101, 20300102, 20300103, 20300104])
    uc = np.array([100.0, 110.0, 90.0, 200.0])
    s = r86.signal(np.array([20300103, 20300104, 20300105, 20300102]), ud, uc, lookback=1)
    assert s[0] == -1.0  # 100 -> 110, rose: short
    assert s[1] == 1.0  # 110 -> 90, fell: long (the 4th's 200 is not used on the 4th)
    assert s[2] == -1.0
    assert np.isnan(s[3])
    assert r86.N_TESTS86 == 169
