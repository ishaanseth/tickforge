"""Round 154: the busy month a year ago."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r154  # noqa: E402


def test_the_bar() -> None:
    assert r154.N_TESTS154 == 244
    assert abs(r154.ALPHA154 - 0.05 / 244) < 1e-12


def test_busy_share() -> None:
    v = np.ones(252)
    assert math.isclose(r154.busy_share(v), 1.0)
    v[:21] = 4.0  # a busy month a year back
    assert r154.busy_share(v) > 2.5
    v[:10] = np.nan
    assert math.isnan(r154.busy_share(v))
