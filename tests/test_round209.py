"""Round 209: implied correlation, carried over days with no file."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r209  # noqa: E402


def test_the_bar() -> None:
    assert r209.N_TESTS209 == 299
    assert abs(r209.ALPHA209 - 0.05 / 299) < 1e-12


def test_carried_fills_only_days_without_a_file() -> None:
    days = [1, 2, 3, 4, 5]
    rho = np.array([0.2, np.nan, np.nan, 0.4, np.nan])
    out = r209.carried(days, rho, has_file={1, 3, 4}, carry=2)
    assert out[1] == 0.2  # no file: carried
    assert math.isnan(out[2])  # a file with no reading stays empty
    assert out[4] == 0.4
    far = r209.carried(days, np.array([0.2, np.nan, np.nan, np.nan, np.nan]), has_file={1}, carry=2)
    assert far[2] == 0.2
    assert math.isnan(far[3])  # more than 2 days back
