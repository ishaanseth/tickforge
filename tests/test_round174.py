"""Round 174: reversal within return-based industries."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r174  # noqa: E402


def test_the_bar() -> None:
    assert r174.N_TESTS174 == 264
    assert abs(r174.ALPHA174 - 0.05 / 264) < 1e-12


def test_reversal_is_against_the_group() -> None:
    rng = np.random.default_rng(3)
    common = rng.normal(0, 0.02, (20, 250))
    x = np.vstack([common[k // 4] + rng.normal(0, 0.002, 250) for k in range(80)])
    x[0, -21:] += 0.01  # stock 0 runs ahead of its group
    out = r174.reversal_scores(x, [f"s{k}" for k in range(80)])
    assert out["s0"] < -0.1
    assert all(abs(out[f"s{k}"]) < 0.1 for k in range(1, 4))
