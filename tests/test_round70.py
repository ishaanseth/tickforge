"""Round 70: futures volume shocks and open-interest growth."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r70  # noqa: E402


def _ctx(traded: list[float], oi: list[float]) -> r10.Ctx10:
    n = len(traded)
    days = np.arange(n) + 20100101
    fut = [{"AAA": np.array([[20300101.0, 100.0, 100.0, traded[i], oi[i]]])} for i in range(n)]
    return r10.Ctx10(days, fut, {}, {"AAA": np.zeros(n)}, np.zeros(n), expiries=[0, n - 1])


def test_volume_shock_is_recent_over_usual() -> None:
    c = _ctx([10.0] * 50 + [30.0] * 5, [1.0] * 55)
    assert r70.volume_shock(r10.Here(c, 54, 20300101), "AAA", {}) == pytest.approx(3.0)
    assert math.isnan(r70.volume_shock(r10.Here(c, 20, 20300101), "AAA", {}))


def test_oi_growth_runs_from_the_last_expiry_day_and_the_bar() -> None:
    c = _ctx([1.0] * 10, [100.0] + [1.0] * 8 + [150.0])
    assert r70.oi_growth(r10.Here(c, 9, 20300101), "AAA", {}) == pytest.approx(0.5)
    assert math.isnan(r70.oi_growth(r10.Here(c, 0, 20300101), "AAA", {}))
    assert r70.N_TESTS70 == 140
