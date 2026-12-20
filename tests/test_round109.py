"""Round 109: selling out-of-the-money stock strangles."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r109  # noqa: E402


def test_the_bar() -> None:
    assert r109.N_TESTS109 == 196
    assert abs(r109.ALPHA109 - 0.05 / 196) < 1e-12


def test_wings_pick_traded_strikes_near_five_percent() -> None:
    # strike, call, close, settle, traded, oi
    opts = np.array([
        [100, 1, 5, 5, 3, 9], [104, 1, 2, 2, 3, 9], [106, 1, 1, 1, 0, 9], [108, 1, 0.5, 0.5, 3, 9],
        [100, 0, 5, 5, 3, 9], [96, 0, 2, 2, 3, 9], [94, 0, 1, 1, 3, 9],
    ], dtype=float)  # fmt: skip
    got = r109.wings(opts, 100.0)
    assert got is not None
    assert got[0][0] == 104  # 106 did not trade; 104 and 106 are nearer 105 than 108
    assert got[1][0] == 96  # 94 and 96 are equally near 95: the higher strike
    assert r109.wings(opts[opts[:, 1] == 1], 100.0) is None


def test_leg_deltas_have_the_right_signs() -> None:
    assert 0 < r109.delta(100, 105, 0.3, 0.08, True) < 0.5
    assert -0.5 < r109.delta(100, 95, 0.3, 0.08, False) < 0
