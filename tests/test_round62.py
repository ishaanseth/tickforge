"""Round 62: four weak edges held together."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r62  # noqa: E402


def test_inverse_vol_weights_add_to_one_and_favour_the_calm_part() -> None:
    parts = {"a": {202101: 0.02, 202102: -0.02, 202103: 0.02}, "b": {202101: 0.01, 202102: -0.01, 202103: 0.01}}
    w = r62.inverse_vol_weights(parts, 202101, 202103)
    assert sum(w.values()) == pytest.approx(1.0)
    assert w["b"] == pytest.approx(2 * w["a"])


def test_combine_treats_a_missing_part_as_zero() -> None:
    parts = {"a": {202101: 0.03, 202102: 0.01}, "b": {202102: 0.05}}
    mo, x = r62.combine(parts, {"a": 0.5, "b": 0.5}, 202101, 202112)
    assert mo.tolist() == [202101, 202102]
    assert np.allclose(x, [0.015, 0.03])


def test_correlation_of_a_part_with_its_double() -> None:
    a = {202101: 0.01, 202102: -0.02, 202103: 0.03}
    c = r62.correlations({"a": a, "b": {m: 2 * v for m, v in a.items()}}, 202101, 202103)
    assert c["a~b"] == pytest.approx(1.0)


def test_bar() -> None:
    assert r62.N_TESTS62 == 126
    assert abs(r62.ALPHA62 - 0.05 / 126) < 1e-12
