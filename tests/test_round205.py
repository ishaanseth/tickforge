"""Round 205: timing the Nifty with foreign buying of new issues."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r205  # noqa: E402

PAGE = (
    "03-Jan-2019 Equity Stock Exchange 2785.19 3186.34 (401.15) (57.63) Rs.69.6089 Primary market & others 13.57"
    " 47.62 (34.05) (4.89) Sub-total 2798.76 3233.96 (435.20) (62.52) Debt"
)


def test_the_bar() -> None:
    assert r205.N_TESTS205 == 295
    assert abs(r205.ALPHA205 - 0.05 / 295) < 1e-12


def test_parse_primary() -> None:
    assert r205.parse_primary(PAGE) == {20190103: -34.05}


def test_readings_light_at_or_below_the_median() -> None:
    days = np.arange(600)
    x = np.r_[np.full(500, 1.0), np.full(100, 5.0)]
    reads = dict(r205.readings(days, x, 1))
    assert math.isnan(reads[10])
    assert reads[450] == 1.0
    assert reads[520] == -1.0
