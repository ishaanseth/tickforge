"""Round 82: price delay and erratic trading."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r82  # noqa: E402


def test_delay_is_near_zero_for_a_prompt_stock_and_high_for_a_slow_one() -> None:
    rng = np.random.default_rng(3)
    m = rng.normal(0, 0.01, 400)
    prompt = m + rng.normal(0, 0.002, 400)
    slow = np.r_[0.0, m[:-1]] + rng.normal(0, 0.002, 400)
    assert r82.delay(prompt, m, 399) < 0.05
    assert r82.delay(slow, m, 399) > 0.9
    assert math.isnan(r82.delay(prompt, m, 100))
    assert r82.N_TESTS82 == 163


def test_r2_is_one_for_an_exact_fit() -> None:
    x = np.arange(10.0)
    assert math.isclose(r82.r2(2 * x + 1, x[:, None]), 1.0)
