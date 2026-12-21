"""Round 172: momentum ranked against beta."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r172  # noqa: E402


def test_the_bar() -> None:
    assert r172.N_TESTS172 == 262
    assert abs(r172.ALPHA172 - 0.05 / 262) < 1e-12


def test_momentum_skips_the_last_month() -> None:
    r = np.zeros(252)
    r[-21:] = 0.05  # the last month does not count
    r[0] = 0.10
    assert math.isclose(r172.momentum(r), 0.10)
    r[:40] = np.nan
    assert math.isnan(r172.momentum(r))
