"""Round 64: realised volatility against implied volatility."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r64  # noqa: E402


def _ctx(cash: np.ndarray) -> r10.Ctx10:
    n = len(cash)
    days = np.array([20270101 + i for i in range(n)])
    fut = [{"AAA": np.array([[20270330.0, 100.0, 100.0, 5.0, 5.0]])} for _ in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": cash}, np.zeros(n), expiries=[n - 1])


def test_realised_vol_annualises_the_daily_spread() -> None:
    cash = np.array([np.nan] + [0.01, -0.01] * 15)
    c = _ctx(cash)
    v = r64.realised(r10.Here(c, len(cash) - 1, 20270330), "AAA", 21)
    assert v == pytest.approx(np.std(cash[-21:], ddof=1) * math.sqrt(252))


def test_realised_vol_needs_most_days() -> None:
    cash = np.array([np.nan] * 10 + [0.01] * 15)
    c = _ctx(cash)
    assert math.isnan(r64.realised(r10.Here(c, len(cash) - 1, 20270330), "AAA", 21))


def test_bar() -> None:
    assert r64.N_TESTS64 == 128
    assert abs(r64.ALPHA64 - 0.05 / 128) < 1e-12
