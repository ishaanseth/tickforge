"""Round 73: basis momentum in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r73  # noqa: E402


def _ctx(near: list[float], nxt: list[float]) -> r10.Ctx10:
    n = len(near)
    days = np.arange(n) + 20100101
    fut = [{"AAA": np.array([[20300101.0, near[i], near[i], 5.0, 5.0], [20300201.0, nxt[i], nxt[i], 5.0, 5.0]])}
           for i in range(n)]  # fmt: skip
    return r10.Ctx10(days, fut, {}, {"AAA": np.zeros(n)}, np.zeros(n), expiries=[n - 1])


def test_spread_returns_compare_the_near_and_next_contracts() -> None:
    c = _ctx([100.0, 102.0], [100.0, 101.0])
    s = r73.spread_returns(c, "AAA")
    assert math.isnan(s[0])
    assert s[1] == pytest.approx(0.01)


def test_basis_momentum_needs_a_year_and_the_bar() -> None:
    near = list(100.0 * 1.001 ** np.arange(300))
    c = _ctx(near, [100.0] * 300)
    assert r73.basis_momentum(r10.Here(c, 299, 20300101), "AAA", {}) == pytest.approx(252 * 0.001, rel=1e-6)
    assert math.isnan(r73.basis_momentum(r10.Here(c, 100, 20300101), "AAA", {}))
    assert r73.N_TESTS73 == 145
