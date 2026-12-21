"""Round 163: selling stock futures after a day of very heavy trading."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r163  # noqa: E402


def test_the_bar() -> None:
    assert r163.N_TESTS163 == 253
    assert abs(r163.ALPHA163 - 0.05 / 253) < 1e-12


def test_max_abnormal() -> None:
    v = np.ones(r163.WINDOW + r163.BASE)
    assert math.isclose(r163.max_abnormal(v), 1.0)
    v[-5] = 7.0
    assert math.isclose(r163.max_abnormal(v), 7.0)
    assert math.isnan(r163.max_abnormal(v[:50]))
