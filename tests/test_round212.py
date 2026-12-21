"""Round 212: India against emerging markets, as a sign for the Nifty."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r212  # noqa: E402


def test_the_bar() -> None:
    assert r212.N_TESTS212 == 302
    assert abs(r212.ALPHA212 - 0.05 / 302) < 1e-12


def test_asof_takes_the_latest_close_within_a_week() -> None:
    d = np.array([20200101, 20200103, 20200110])
    v = np.array([1.0, np.nan, 3.0])
    assert r212.asof(d, v, 20200105) == 1.0
    assert math.isnan(r212.asof(d, v, 20200109))  # 8 days after the last good close
    assert r212.asof(d, v, 20200110) == 3.0


def test_relative_return_in_dollars() -> None:
    d = np.array([20200101, 20200201])
    nifty, rupee, eem = np.array([100.0, 110.0]), np.array([70.0, 77.0]), np.array([40.0, 42.0])
    # India in dollars is flat (10% up, rupee 10% weaker); EEM rose 5%
    assert math.isclose(r212.relative(d, nifty, d, rupee, d, eem, 20200101, 20200201), -0.05)
