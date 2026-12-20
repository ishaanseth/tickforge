"""Round 112: speculative call buying."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r112  # noqa: E402


def test_the_bar() -> None:
    assert r112.N_TESTS112 == 199
    assert abs(r112.ALPHA112 - 0.05 / 199) < 1e-12


def test_share_of_contracts_in_out_of_the_money_calls() -> None:
    # strike, call, close, traded, oi
    opts = np.array([[100, 1, 5, 50, 0], [106, 1, 1, 30, 0], [110, 1, 0.5, 20, 0], [94, 0, 1, 100, 0]], dtype=float)
    assert math.isclose(r112.otm_call_share(opts, 100.0), 50 / 200)
    assert math.isnan(r112.otm_call_share(opts[:2], 100.0))  # 80 contracts is too few
