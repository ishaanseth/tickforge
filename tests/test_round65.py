"""Round 65: idiosyncratic volatility in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r65  # noqa: E402


def _ctx(cash: np.ndarray, mkt: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.array([20270101 + i for i in range(n)])
    fut = [{"AAA": np.array([[20270330.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, mkt, expiries=[n - 1])


def test_a_share_that_only_follows_the_market_has_no_idiosyncratic_vol() -> None:
    rng = np.random.default_rng(0)
    mkt = rng.normal(0, 0.01, 30)
    c = _ctx(1.5 * mkt + 0.001, mkt)
    assert r65.idio_vol(r10.Here(c, 29, 20270330), "AAA", 21) == pytest.approx(0.0, abs=1e-12)


def test_noise_adds_idiosyncratic_vol_and_the_score_buys_the_calm() -> None:
    rng = np.random.default_rng(1)
    mkt = rng.normal(0, 0.01, 30)
    c = _ctx(mkt + rng.normal(0, 0.02, 30), mkt)
    v = r65.idio_vol(r10.Here(c, 29, 20270330), "AAA", 21)
    assert 0.01 < v < 0.04
    assert r65.calm(r10.Here(c, 29, 20270330), "AAA", {"days": 21}) == pytest.approx(-v)


def test_needs_most_days_and_the_bar() -> None:
    c = _ctx(np.full(30, np.nan), np.zeros(30))
    assert math.isnan(r65.idio_vol(r10.Here(c, 29, 20270330), "AAA", 21))
    assert r65.N_TESTS65 == 129
