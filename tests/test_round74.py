"""Round 74: price acceleration and return skewness."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r74  # noqa: E402


def _ctx(cash: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.arange(n) + 20100101
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, np.zeros(n), expiries=[n - 1])


def test_acceleration_compares_the_last_half_year_with_the_one_before() -> None:
    cash = np.zeros(300)
    cash[-126:] = 0.001
    v = r74.acceleration(r10.Here(_ctx(cash), 299, 20300101), "AAA", {})
    assert v == pytest.approx(1.001**126 - 1)


def test_skew_score_is_lower_for_a_lottery_like_share_and_the_bar() -> None:
    rng = np.random.default_rng(0)
    calm = rng.normal(0, 0.01, 300)
    lottery = calm.copy()
    lottery[-10] = 0.3
    a = r74.low_skew(r10.Here(_ctx(calm), 299, 20300101), "AAA", {})
    b = r74.low_skew(r10.Here(_ctx(lottery), 299, 20300101), "AAA", {})
    assert b < a
    assert math.isnan(r74.low_skew(r10.Here(_ctx(calm), 100, 20300101), "AAA", {}))
    assert r74.N_TESTS74 == 147
