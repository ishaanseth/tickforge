"""Round 159: slow reaction to the rupee."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r159  # noqa: E402


def test_the_bar() -> None:
    assert r159.N_TESTS159 == 249
    assert abs(r159.ALPHA159 - 0.05 / 249) < 1e-12


def test_rupee_moves_use_only_earlier_dates() -> None:
    dates = np.array([20200102, 20200103, 20200106])
    fx_days = np.array([20200101, 20200102, 20200103, 20200106])
    fx = np.array([70.0, 71.0, 72.0, 99.0])
    x = r159.rupee_moves(dates, fx_days, fx)
    assert math.isnan(x[0])
    assert math.isclose(x[1], math.log(71 / 70))
    assert math.isclose(x[2], math.log(72 / 71))  # the 6 January close is not used on 6 January


def test_fx_beta() -> None:
    rng = np.random.default_rng(2)
    m, x = rng.normal(0, 0.01, 252), rng.normal(0, 0.003, 252)
    assert math.isclose(r159.fx_beta(1.1 * m + 0.4 * x, m, x), 0.4, abs_tol=1e-9)
