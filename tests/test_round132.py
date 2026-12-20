"""Round 132: rising against falling average trade size."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r132  # noqa: E402


def test_the_bar() -> None:
    assert r132.N_TESTS132 == 222
    assert abs(r132.ALPHA132 - 0.05 / 222) < 1e-12


def test_trades_are_read_for_eq_rows_with_a_trade() -> None:
    text = "SYMBOL,SERIES,TOTTRDVAL,TOTALTRADES\nA,EQ,1000,10\nB,EQ,0,0\nC,BE,500,5\n"
    assert r132.parse_trades(text) == {"A": (1000.0, 10.0)}


def test_size_change_is_the_log_ratio_of_average_trade_sizes() -> None:
    before = np.tile([[1000.0, 10.0]], (r132.LONG, 1))  # 100 a trade
    recent = np.tile([[2000.0, 10.0]], (r132.SHORT, 1))  # 200 a trade
    assert math.isclose(r132.size_change(np.vstack([before, recent])), math.log(2.0))
    assert math.isnan(r132.size_change(recent))
