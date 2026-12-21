"""Round 167: closes above the day's midpoint, ranked against beta."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import betaneutral  # noqa: E402
import r167  # noqa: E402


def test_the_bar() -> None:
    assert r167.N_TESTS167 == 257
    assert abs(r167.ALPHA167 - 0.05 / 257) < 1e-12


def test_slope() -> None:
    m = np.linspace(-0.02, 0.02, 252)
    assert math.isclose(betaneutral.slope(1.3 * m + 0.001, m), 1.3)
    assert math.isnan(betaneutral.slope(m[:100], m[:100]))


def test_residuals_carry_no_beta() -> None:
    beta = {"a": 0.5, "b": 1.0, "c": 1.5, "d": 2.0}
    raw = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 4.5}
    res = betaneutral.residualise(raw, beta)
    b = np.array([beta[k] for k in res])
    e = np.array([res[k] for k in res])
    assert abs(float(e.sum())) < 1e-9
    assert abs(float(b @ e)) < 1e-9
    assert res["d"] > 0
