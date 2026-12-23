"""Round 250: liquid shares held only during the session, picked by a model trained on earlier years."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r250  # noqa: E402


def test_the_bar() -> None:
    assert r250.N_TESTS250 == 340
    assert abs(r250.ALPHA250 - 0.05 / 340) < 1e-12


def test_round_trip_cost_is_about_ten_basis_points() -> None:
    assert 0.00095 < r250.round_trip() < 0.00105
    assert abs(r250.round_trip(1.5) - 1.5 * r250.round_trip()) < 1e-12


def test_rank_is_scaled_and_missing_is_zero() -> None:
    x = np.array([[1.0, 2.0, np.nan, 3.0]])
    m = np.array([[True, True, True, True]])
    r = r250.rank_cs(x, m)
    assert list(r[0]) == [-0.5, 0.0, 0.0, 0.5]


def test_book_buys_top_sells_bottom_and_missing_earns_nothing() -> None:
    tab = {"target_day": np.array([20210104] * 4), "y": np.array([0.02, 0.01, np.nan, -0.01])}
    pred = np.array([4.0, 3.0, 2.0, 1.0])
    d, r = r250.daily_book(tab, pred, 1, gross=True)
    assert list(d) == [20210104]
    assert abs(r[0] - 0.03) < 1e-12
    _, r2 = r250.daily_book(tab, pred, 2, gross=True)
    assert abs(r2[0] - (0.02 + 0.01 + 0.0 + 0.01) / 2) < 1e-12


def test_walk_forward_trains_only_on_earlier_target_days() -> None:
    pytest.importorskip("lightgbm")  # the model needs it; CI installs only the package's own dependencies
    rng = np.random.default_rng(0)
    n = 4000
    day = np.repeat(np.arange(n // 40), 40) + 20100101
    td = np.where(np.arange(n) < n // 2, 20101231, 20110103)
    tab = {"day": day, "target_day": td, "X": rng.normal(size=(n, 3)).astype(np.float32), "y": rng.normal(size=n)}
    tab["y"][td >= 20110101] = np.nan  # the future is unknown: training must not need it
    p = r250.walk_forward(tab, [2011])
    assert np.isfinite(p[td >= 20110101]).all()
    assert np.isnan(p[td < 20110101]).all()
