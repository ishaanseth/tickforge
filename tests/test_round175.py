"""Round 175: timing the Nifty with the market's delivery share."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r175  # noqa: E402


def test_the_bar() -> None:
    assert r175.N_TESTS175 == 265
    assert abs(r175.ALPHA175 - 0.05 / 265) < 1e-12


def test_delivery_share_is_rupee_weighted() -> None:
    deliv = np.full((100, 200), 0.4)
    deliv[:, :100] = 0.8
    value = np.full((100, 200), 2e6)
    value[:, :100] = 6e6
    assert math.isclose(r175.delivery_share(deliv, value), (0.8 * 3 + 0.4) / 4)
    value[:] = 1e5
    assert math.isnan(r175.delivery_share(deliv, value))


def test_readings_use_the_last_24_months() -> None:
    vals = {200000 + 100 * (k // 12) + k % 12 + 1: (k, float(k)) for k in range(30)}
    reads = r175.readings175(vals)
    assert all(math.isnan(s) for _, s in reads[:20])
    assert reads[25][1] == 1.0
