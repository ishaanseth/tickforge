"""Round 190: fading foreign investors' daily flows, held longer."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r190  # noqa: E402


def test_the_bar() -> None:
    assert r190.N_TESTS190 == 280
    assert abs(r190.ALPHA190 - 0.05 / 280) < 1e-12


def test_faded_turns_the_sign() -> None:
    days = np.arange(20100101, 20100101 + 300)
    x = np.r_[np.zeros(260), np.ones(40)]
    reads = r190.faded(days, x, 1)
    assert math.isnan(reads[0][1])
    assert reads[-1][1] == -1.0


def test_unheld() -> None:
    reads = [(20100115, math.nan), (20100215, 1.0)]
    assert r190.unheld(reads, np.array([201001, 201002, 201003])) == 1 / 3
