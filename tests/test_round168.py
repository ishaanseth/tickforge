"""Round 168: return kurtosis."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r168  # noqa: E402


def test_the_bar() -> None:
    assert r168.N_TESTS168 == 258
    assert abs(r168.ALPHA168 - 0.05 / 258) < 1e-12


def test_kurtosis() -> None:
    x = np.tile([1.0, -1.0], 32)
    assert math.isclose(r168.kurtosis(x), 1.0)
    y = np.zeros(63)
    y[0] = 1.0
    assert r168.kurtosis(y) > 50
    assert math.isnan(r168.kurtosis(x[:40]))
