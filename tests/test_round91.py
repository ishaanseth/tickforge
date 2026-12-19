"""Round 91: timing the Nifty with how closely its stocks move together."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r91  # noqa: E402


def test_average_correlation_matches_the_pairwise_mean() -> None:
    rng = np.random.default_rng(5)
    common = rng.normal(size=(400, 1))
    r = 0.6 * common + 0.8 * rng.normal(size=(400, 6))
    c = np.corrcoef(r.T)
    pairwise = (c.sum() - 6) / 30
    assert math.isclose(r91.avg_corr(r), pairwise, abs_tol=0.03)
    assert r91.N_TESTS91 == 175
