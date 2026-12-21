"""Round 155: liquidity risk."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r155  # noqa: E402


def test_the_bar() -> None:
    assert r155.N_TESTS155 == 245
    assert abs(r155.ALPHA155 - 0.05 / 245) < 1e-12


def test_illiquidity_innovation_doubles() -> None:
    ret = np.full((2, 60), 0.01)
    ret[1] = 0.02  # every share moves twice as much on the same rupees
    value = np.full((2, 60), 1e7)
    u = r155.illiquidity_innovation(ret, value)
    assert math.isnan(u[0])
    assert math.isclose(u[1], math.log(2))


def test_u_beta() -> None:
    rng = np.random.default_rng(1)
    m, u = rng.normal(0, 0.01, 252), rng.normal(0, 0.1, 252)
    r = 0.9 * m - 0.03 * u
    assert math.isclose(r155.u_beta(r, m, u), -0.03, abs_tol=1e-9)
    assert math.isnan(r155.u_beta(r[:100], m[:100], u[:100]))
