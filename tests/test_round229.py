"""Round 229: three fit-year near misses held together."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r229  # noqa: E402


def test_the_bar() -> None:
    assert r229.N_TESTS229 == 319
    assert abs(r229.ALPHA229 - 0.05 / 319) < 1e-12


def test_combine_weights_each_sleeve_beyond_its_market() -> None:
    legs = {"a": (np.array([202001, 202002]), np.array([0.02, 0.01]), np.array([0.01, 0.0])),
            "b": (np.array([202002]), np.array([0.03]), np.array([0.02]))}  # fmt: skip
    m, x = r229.combine(legs, {"a": 1.0, "b": 0.5}, {"a": 0.25, "b": 0.75})
    assert m.tolist() == [202001, 202002]
    assert np.allclose(x, [0.25 * 0.01, 0.25 * 0.01 + 0.75 * 0.02])
