"""Round 152: timing the Nifty with return dispersion."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r152  # noqa: E402


def test_the_bar() -> None:
    assert r152.N_TESTS152 == 242
    assert abs(r152.ALPHA152 - 0.05 / 242) < 1e-12


def test_dispersion_of_monthly_returns() -> None:
    n = 600
    r = np.zeros((20, n))
    r[0, : n // 2] = 0.1  # half the shares up 10% in the month, half flat
    v = np.full((20, n), 2e6)
    assert math.isclose(r152.dispersion(r, v), 0.05, rel_tol=1e-9)
    assert math.isnan(r152.dispersion(r[:, :100], v[:, :100]))
    v[:, :] = 1e5  # too thinly traded
    assert math.isnan(r152.dispersion(r, v))
