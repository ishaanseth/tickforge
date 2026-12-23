"""Round 255: four retail breakout setups on the Nifty and Bank Nifty."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r255  # noqa: E402


def test_the_bar() -> None:
    assert r255.N_TESTS255 == 348


def test_stop_fills_only_after_a_near_side_open_and_both_sides_are_booked() -> None:
    df = pd.DataFrame({"o": [100.0, 101.0, 106.0, 100.0], "h": [105.0, 106.0, 107.0, 110.0],
                       "l": [95.0, 100.0, 105.5, 90.0], "c": [102.0, 104.0, 106.5, 100.0]})  # fmt: skip
    r = r255.trades(df, "prev_range", 0.0, gross=True)
    assert r[0] == 0.0
    assert abs(r[1] - (104.0 / 105.0 - 1.0)) < 1e-12  # opened below 105, high reached it
    assert r[2] == 0.0  # opened above yesterday's high of 106: no fill at the open
    # opened below yesterday's low of 105.5, so only the buy at 107 fills
    assert abs(r[3] - (100.0 / 107.0 - 1.0)) < 1e-12
    df2 = pd.DataFrame({"o": [100.0, 100.0], "h": [101.0, 102.0], "l": [99.0, 98.0], "c": [100.0, 100.0]})
    both = (100.0 / 101.0 - 1.0) + (99.0 / 100.0 - 1.0)
    assert abs(r255.trades(df2, "prev_range", 0.0, gross=True)[1] - both) < 1e-12


def test_levels_use_only_earlier_days() -> None:
    df = pd.DataFrame({"o": [1.0, 2.0], "h": [3.0, 9.0], "l": [0.5, 1.0], "c": [2.0, 5.0]})
    lv = r255.levels(df, "cpr")
    assert np.isnan(lv["buy"].iloc[0])
    p, bc = (3.0 + 0.5 + 2.0) / 3.0, (3.0 + 0.5) / 2.0
    assert abs(lv["buy"].iloc[1] - max(2 * p - bc, bc)) < 1e-12
