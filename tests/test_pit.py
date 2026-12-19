"""The pass bar of docs/METHOD.md."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import pit  # noqa: E402


def test_bootstrap_p_is_small_for_a_strong_series_and_large_for_noise() -> None:
    rng = np.random.default_rng(0)
    strong = 0.02 + 0.01 * rng.standard_normal(72)
    noise = 0.01 * rng.standard_normal(72)
    assert pit.bootstrap_p(strong, draws=4000) < 0.001
    assert pit.bootstrap_p(noise - noise.mean(), draws=4000) > 0.2


def test_judge_needs_every_check() -> None:
    months = np.array([y * 100 + m for y in range(2021, 2027) for m in range(1, 13)])
    rng = np.random.default_rng(1)
    r = 0.01 + 0.005 * rng.standard_normal(len(months))
    ok = pit.judge(months, r, r - 0.002, 0.0004)
    assert ok["passes"]
    weak_costs = pit.judge(months, r, r - 0.02, 0.0004)
    assert not weak_costs["passes"]
    assert not weak_costs["checks"]["costs_x1.5"]
