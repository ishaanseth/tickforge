"""Rounds 251 and 252: a weekly book of stock futures picked by a model trained on earlier years."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r251  # noqa: E402
import r252  # noqa: E402


def test_the_bars() -> None:
    assert r251.N_TESTS251 == 341
    assert r252.N_TESTS252 == 342
    assert abs(r252.ALPHA252 - 0.05 / 342) < 1e-12


def test_futures_round_trip() -> None:
    assert 0.0013 < r251.round_trip() < 0.00132


def test_nearest_contract_after_a_day() -> None:
    rows = [(20200130, 100.0, 5.0), (20200227, 101.0, 1.0), (20200326, 0.0, 0.0)]
    assert r251.near(rows, 20200129) == (20200130, 100.0, 5.0)
    assert r251.near(rows, 20200130) == (20200227, 101.0, 1.0)
    assert r251.near(rows, 20200227) is None


def test_fill_takes_share_moves_and_carries_the_universe() -> None:
    dates = np.array([1, 2, 3, 4])
    fret = np.array([[0.01], [0.02], [np.nan], [np.nan]])
    traded = np.array([[True], [True], [False], [False]])
    sret = np.array([[0.1], [0.2], [0.3], [0.4]])
    have = np.array([True, True, False, True])
    f, t, filled = r252.fill(dates, fret, traded, sret, have)
    assert list(filled) == [False, False, True, True]
    assert list(f[:, 0]) == [0.01, 0.02, 0.3, 0.4]
    assert t[2, 0]
