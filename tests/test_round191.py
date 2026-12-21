"""Round 191: fading only extreme weeks of foreign investors' daily flows."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r191  # noqa: E402


def test_the_bar() -> None:
    assert r191.N_TESTS191 == 281
    assert abs(r191.ALPHA191 - 0.05 / 281) < 1e-12


def test_extremes_three_states() -> None:
    days = np.arange(20100101, 20100101 + 270)
    x = np.r_[np.linspace(0.0, 1.0, 250), np.full(20, 0.5)]
    x[255] = 5.0
    x[260] = -5.0
    reads = dict(r191.extremes(days, x, 90))
    assert math.isnan(reads[days[0]])
    assert reads[days[250]] == 0.0
    assert reads[days[255]] == -1.0
    assert reads[days[260]] == 1.0


def test_positions3_holds_from_two_days_later() -> None:
    dates = np.arange(10)
    w = r191.positions3(dates, [(2, -1.0), (5, 0.0)])
    assert np.isnan(w[:4]).all()
    assert (w[4:7] == -1.0).all()
    assert (w[7:] == 0.0).all()
