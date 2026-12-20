"""Round 124: cash-and-carry on the dearest stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r124  # noqa: E402


def test_the_bar() -> None:
    assert r124.N_TESTS124 == 214
    assert abs(r124.ALPHA124 - 0.05 / 214) < 1e-12


def test_costs_include_both_taxes_on_shares() -> None:
    # 0.1% tax buying the shares, 0.1% on delivery at expiry, the future's 0.05% sale tax, slippage and fees
    assert 0.0035 < r124.trade_cost() < 0.005
    assert r124.trade_cost(0.0) == 0.0


def test_dividends_in_the_window_only_and_ordinary_only() -> None:
    days = np.array([20200101, 20200110, 20200120, 20200201])
    closes = np.array([100.0, 100.0, 50.0, 50.0])
    divs = {"ABC": (days, closes, [(20200110, 1.0), (20200120, 0.5), (20200201, 5.0)])}
    assert math.isclose(r124.div_yield(divs, "ABC", 20200105, 20200125), 0.01 + 0.005)  # each over the day before
    assert r124.div_yield(divs, "ABC", 20200110, 20200125) == 0.005  # an ex-date on the entry day is not held
    assert r124.div_yield(divs, "ABC", 20200125, 20200205) == 0.0  # 10% of the price: taken as adjusted by NSE
    assert r124.div_yield(divs, "XYZ", 20200101, 20201231) == 0.0
