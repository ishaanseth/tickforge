"""Round 222: prospect theory value in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r222  # noqa: E402


def test_the_bar() -> None:
    assert r222.N_TESTS222 == 312
    assert abs(r222.ALPHA222 - 0.05 / 312) < 1e-12


def test_ptv_of_a_sure_gain_is_its_value() -> None:
    assert math.isclose(r222.ptv(np.array([0.05] * 10)), 0.05**0.88)


def test_loss_aversion_makes_a_fair_coin_negative() -> None:
    assert r222.ptv(np.array([0.1, -0.1])) < 0


def test_weights_sum_to_one_on_each_side() -> None:
    assert math.isclose(r222.weight(1.0, 0.61), 1.0)
    assert r222.weight(0.0, 0.69) == 0.0


def test_prev_months_cross_the_year() -> None:
    assert r222.prev_months(202002, 3) == [201911, 201912, 202001]


def test_monthly_returns_need_enough_days() -> None:
    dates = np.array([20200101 + i for i in range(20)] + [20200201, 20200202])
    r = np.array([0.01] * 20 + [0.5, 0.5])
    out = r222.monthly_returns(dates, r)
    assert math.isclose(out[202001], 1.01**20 - 1)
    assert 202002 not in out
