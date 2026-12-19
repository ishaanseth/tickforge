"""Round 72: downside beta and coskewness."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r72  # noqa: E402


def _ctx(cash: np.ndarray, mkt: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.arange(n) + 20100101
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, mkt, expiries=[n - 1])


def test_downside_beta_reads_only_down_days() -> None:
    rng = np.random.default_rng(0)
    mkt = rng.normal(0, 0.01, 300)
    share = np.where(mkt < mkt[-252:].mean(), 2.0 * mkt, 0.5 * mkt)
    v = r72.downside_beta(r10.Here(_ctx(share, mkt), 299, 20300101), "AAA", {})
    assert v == pytest.approx(2.0, abs=0.05)


def test_coskew_sign_and_the_bar() -> None:
    rng = np.random.default_rng(1)
    mkt = rng.normal(0, 0.01, 300)
    convex = mkt**2 * 50 + rng.normal(0, 0.001, 300)  # rises when the market moves either way: positive coskewness
    assert r72.coskew(r10.Here(_ctx(convex, mkt), 299, 20300101), "AAA", {}) < 0
    assert math.isnan(r72.coskew(r10.Here(_ctx(convex, mkt), 100, 20300101), "AAA", {}))
    assert r72.N_TESTS72 == 144
