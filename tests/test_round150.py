"""Round 150: sensitivity to India VIX."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r150  # noqa: E402


def test_the_bar() -> None:
    assert r150.N_TESTS150 == 240
    assert abs(r150.ALPHA150 - 0.05 / 240) < 1e-12


def test_vix_beta_recovers_the_coefficient() -> None:
    rng = np.random.default_rng(0)
    m, v = rng.normal(0, 0.01, 21), rng.normal(0, 0.01, 21)
    r = 0.001 + 0.8 * m - 0.5 * v
    assert math.isclose(r150.vix_beta(r, m, v, 21), -0.5, abs_tol=1e-9)
    r[:5] = np.nan
    assert math.isnan(r150.vix_beta(r, m, v, 21))
