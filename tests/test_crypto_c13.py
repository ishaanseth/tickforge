"""Crypto round C13: windows and bar, C12's rules reused unchanged, and the extra exposure and P&L-part reports."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c12
import c13


def test_windows_bar_and_rules() -> None:
    assert c13.FIT == (20200601, 20221231)
    assert c13.TEST == (20230101, 20261130)
    assert abs(0.05 / c13.CRYPTO_N - 0.00167) < 1e-5
    assert c13.GRID == (0.10, 0.20, 0.30)
    assert (c12.TOP, c12.MIN_DAYS, c12.LOOK, c12.MIN_COINS) == (30, 90, 30, 15)
    assert (c12.SPOT_SIDE, c12.PERP_SIDE) == (0.003, 0.0007)


def _days(start: str, n: int) -> np.ndarray:
    return np.array([int(x.strftime("%Y%m%d")) for x in pd.date_range(start, periods=n)])


def test_exposure_counts_weeks_and_coins() -> None:
    days = _days("2020-06-01", 28)  # a Monday; Sundays at index 6, 13, 20, 27
    w = np.zeros((28, 3))
    w[8:15, :2] = 0.5  # Sunday 6's book: two coins over days 8 .. 14
    e = c13.exposure(days, w, 20200601, 20200628)
    # Sundays 6, 13 and 20 have a day t + 2 inside the panel; only Sunday 6 is invested
    assert abs(e["share_weeks_invested"] - 1 / 3) < 1e-12
    assert abs(e["avg_coins_held_all_days"] - 14 / 28) < 1e-12
    assert e["avg_coins_held_invested_days"] == 2.0


def test_parts_split_funding_and_basis() -> None:
    days = _days("2021-01-01", 59)
    basis = np.full((59, 1), -0.001)
    fund = np.full((59, 1), 0.002)
    w = np.full((59, 1), 0.5)
    p = c13.parts(days, basis, fund, w, 20210101, 20210228)
    # January 31 days, February 28 days: mean monthly sum x 12
    assert abs(p["funding_earned_ann"] - 0.5 * 0.002 * (31 + 28) / 2 * 12) < 1e-12
    assert abs(p["basis_drift_ann"] + 0.5 * 0.001 * (31 + 28) / 2 * 12) < 1e-12
    assert abs(p["by_year"][2021]["funding"] - 0.5 * 0.002 * 59) < 1e-12
