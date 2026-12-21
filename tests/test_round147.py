"""Round 147: following proprietary desks in index futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r147  # noqa: E402


def test_the_bar() -> None:
    assert r147.N_TESTS147 == 237
    assert abs(r147.ALPHA147 - 0.05 / 237) < 1e-12


def test_readings_use_only_earlier_days() -> None:
    days = np.arange(20200101, 20200101 + 300)
    x = np.r_[np.full(299, 0.5), 0.9]
    reads = r147.readings(days, x, 1)
    assert math.isnan(reads[100][1])  # fewer than 200 earlier days
    assert reads[-1] == (int(days[-1]), 1.0)
