"""Round 262: legs enter at 9:20, stop on a later bar's high, otherwise exit at 15:15."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r262


def bars(rows: list[tuple[int, float, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["t", "open", "high", "close"])


def test_entry_at_920_and_exit_at_1515() -> None:
    b = bars([(915, 90, 95, 99), (920, 100, 101, 100), (1000, 95, 110, 96), (1515, 80, 82, 81), (1520, 70, 70, 70)])
    assert r262.leg_trade(b, None) == (100.0, 81.0)


def test_stop_on_high_fills_at_level_or_gap() -> None:
    b = bars([(920, 100, 101, 100), (1000, 120, 130, 125), (1510, 80, 82, 81)])
    assert r262.leg_trade(b, 0.25) == (100.0, 125.0)
    assert r262.leg_trade(b, 0.1) == (100.0, 120.0)  # opened through the stop: filled at the open


def test_no_auction_fill_and_unpriced_without_exit_bar() -> None:
    assert r262.leg_trade(bars([(915, 100, 101, 100), (1515, 90, 90, 90)]), None) is None
    assert r262.leg_trade(bars([(920, 100, 101, 100), (1400, 90, 90, 90)]), None) is None


def test_costs_are_positive_and_scale() -> None:
    c = r262.leg_cost(100.0, 75, "sell")
    assert c > 1.0
    assert abs(r262.leg_cost(100.0, 75, "sell", 1.5) - 1.5 * c) < 1e-12
