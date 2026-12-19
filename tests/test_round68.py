"""Round 68: put-call ratio and frog in the pan."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r68  # noqa: E402


def _ctx(cash: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.array([20100101 + i for i in range(n)])
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, np.zeros(n), expiries=[n - 1])


def test_steady_winners_score_above_jumpy_winners_and_losers_below_zero() -> None:
    steady = np.full(260, 0.001)
    jumpy = np.r_[np.full(230, -0.0005), [0.2], np.full(29, 0.0)]
    falling = np.full(260, -0.001)
    s, j, f = (r68.frog(r10.Here(_ctx(x), 259, 20300101), "AAA", {}) for x in (steady, jumpy, falling))
    assert s > j
    assert f < 0


def test_put_call_direction_is_fixed_and_the_bar() -> None:
    assert {q["side"] for q in r68.IDEAS68["pcr"].grid} == {"low"}
    assert r68.N_TESTS68 == 136
