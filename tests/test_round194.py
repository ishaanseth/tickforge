"""Round 194: dear-looking against cheap-looking share prices in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r194  # noqa: E402
from r10 import Ctx10, Here  # noqa: E402


def test_the_bar() -> None:
    assert r194.N_TESTS194 == 284
    assert abs(r194.ALPHA194 - 0.05 / 284) < 1e-12


def test_log_price_uses_the_period_contract() -> None:
    # columns: expiry, close, settlement, contracts, ...
    rows = np.array([[20200130.0, 100.0, 99.0, 5.0, 0.0], [20200227.0, 101.0, 100.0, 3.0, 0.0]])
    c = Ctx10(days=np.array([20200101]), fut=[{"ABC": rows}], opt={}, cash={}, mkt=np.zeros(1), expiries=[0])
    assert math.isclose(r194.log_price(Here(c, 0, 20200227), "ABC", {}), math.log(101.0))
    assert math.isnan(r194.log_price(Here(c, 0, 20200227), "XYZ", {}))
