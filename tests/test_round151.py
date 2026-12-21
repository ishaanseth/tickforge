"""Round 151: salience theory."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r151  # noqa: E402


def test_the_bar() -> None:
    assert r151.N_TESTS151 == 241
    assert abs(r151.ALPHA151 - 0.05 / 241) < 1e-12


def test_salient_gain_gives_positive_st() -> None:
    m = np.zeros(21)
    r = np.full(21, 0.001)
    r[10] = 0.08  # one standout gain
    assert r151.salience_st(r, m) > 0
    r[10] = -0.08  # one standout loss
    assert r151.salience_st(r, m) < 0
    r[:7] = np.nan
    assert math.isnan(r151.salience_st(r, m))
