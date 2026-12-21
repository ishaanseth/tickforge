"""Round 188: a learned map from last month's daily returns."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r188  # noqa: E402


def test_the_bar() -> None:
    assert r188.N_TESTS188 == 278
    assert abs(r188.ALPHA188 - 0.05 / 278) < 1e-12


def test_features_sorted_and_complete() -> None:
    r = np.arange(30, dtype=float)
    f = r188.features(r)
    assert f is not None
    assert f[0] == 29.0
    assert f[-1] == 9.0
    r[-3] = np.nan
    assert r188.features(r) is None


def test_slopes_recover_a_linear_map() -> None:
    rng = np.random.default_rng(0)
    x = rng.normal(size=(400, 3))
    y = 0.5 + x @ np.array([1.0, -2.0, 0.5])
    assert np.allclose(r188.slopes(x, y), [1.0, -2.0, 0.5], atol=0.15)


def test_weights_need_enough_months() -> None:
    ends = np.arange(20100101, 20100101 + 40)
    rows = np.ones((40, 21))
    assert r188.weights(ends, rows, 20100101 + 30) is None
    w = r188.weights(ends, rows, 20100101 + 39)
    assert w is not None
    assert np.allclose(w, 1.0)
