"""Round 195: the Supertrend rule on Nifty futures."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r195  # noqa: E402


def test_the_bar() -> None:
    assert r195.N_TESTS195 == 285
    assert abs(r195.ALPHA195 - 0.05 / 285) < 1e-12


def test_supertrend_flips_on_a_break() -> None:
    up = np.linspace(100.0, 130.0, 30)
    down = np.linspace(130.0, 80.0, 30)
    cl = np.r_[up, down]
    hi, lo = cl + 1.0, cl - 1.0
    tr = r195.supertrend(hi, lo, cl, n=5, mult=2.0)
    assert np.isnan(tr[:4]).all()
    assert tr[29] == 1.0
    assert tr[-1] == -1.0


def test_bad_days_carry_the_trend() -> None:
    cl = np.linspace(100.0, 130.0, 20)
    hi, lo = cl + 1.0, cl - 1.0
    hi[15] = np.nan
    tr = r195.supertrend(hi, lo, cl, n=5, mult=2.0)
    assert tr[15] == tr[14]
