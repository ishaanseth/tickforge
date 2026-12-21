"""Round 192: long-term winners in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r192  # noqa: E402


def test_the_bar() -> None:
    assert r192.N_TESTS192 == 282
    assert abs(r192.ALPHA192 - 0.05 / 282) < 1e-12


def test_long_run_window() -> None:
    r = np.zeros(800)
    r[800 - 756] = 0.10  # the oldest day in the window
    r[800 - 253] = 0.10  # the newest day in the window
    r[800 - 252] = 5.0  # the last year is left out
    assert math.isclose(r192.long_run(r, 800), 1.1 * 1.1 - 1.0)
    assert math.isnan(r192.long_run(r, 700))
    r[50:600] = np.nan
    assert math.isnan(r192.long_run(r, 800))
