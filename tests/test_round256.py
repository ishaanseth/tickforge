"""Round 256: four retail swing-trading indicators on the Nifty future."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r256  # noqa: E402


def test_the_bar() -> None:
    assert r256.N_TESTS256 == 352


def test_supertrend_follows_a_steady_trend() -> None:
    c = pd.Series(np.linspace(100, 200, 60))
    t = r256.supertrend(c + 1, c - 1, c)
    assert t[-1] == 1.0
    c2 = pd.Series(np.linspace(200, 100, 60))
    assert r256.supertrend(c2 + 1, c2 - 1, c2)[-1] == -1.0


def test_connors_needs_the_200_day_average() -> None:
    c = pd.Series(np.linspace(100, 120, 150))
    assert np.isnan(r256.connors(c)).all()
