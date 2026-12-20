"""Round 142: option-active stock futures in the week after expiry."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r142  # noqa: E402


def test_the_bar() -> None:
    assert r142.N_TESTS142 == 232
    assert abs(r142.ALPHA142 - 0.05 / 232) < 1e-12


def test_activity_counts_only_later_contracts() -> None:
    fut = np.array([[20200130, 100.0, 100.0, 5, 900.0], [20200227, 101.0, 101.0, 1, 100.0]])
    opt = {(20200130, True): 5000.0, (20200227, True): 150.0, (20200227, False): 50.0}
    assert math.isclose(r142.activity_after(opt, fut, 20200130), 2.0)
    assert math.isnan(r142.activity_after({(20200130, True): 1.0}, fut, 20200130))
