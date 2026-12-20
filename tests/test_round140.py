"""Round 140: option-active stock futures in the expiry week."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r140  # noqa: E402


def test_the_bar() -> None:
    assert r140.N_TESTS140 == 230
    assert abs(r140.ALPHA140 - 0.05 / 230) < 1e-12


def test_activity_is_option_over_futures_open_interest() -> None:
    fut = np.array([[20200130, 100.0, 100.0, 5, 300.0], [20200227, 101.0, 101.0, 1, 100.0]])
    assert math.isclose(r140.activity({(20200130, True): 600.0, (20200130, False): 200.0}, fut), 2.0)
    assert math.isnan(r140.activity({}, fut))
    assert math.isnan(r140.activity({(20200130, True): 1.0}, None))
