"""Round 32: the slope of option volatility across expiries."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r7  # noqa: E402
import r32  # noqa: E402


def chain(f: float, t: float, sig: float, strikes: list[float]) -> np.ndarray:
    """Calls and puts priced by undiscounted Black-76, all traded (round 12's columns)."""
    rows = []
    for k in strikes:
        both = r7.b76(f, k, sig, t)[0]
        rows.append([k, 1.0, 0.5 * (both + f - k), 0.0, 5.0, 10.0])
        rows.append([k, 0.0, 0.5 * (both - f + k), 0.0, 5.0, 10.0])
    return np.array(rows)


def test_far_expiry_skips_the_near_one_and_its_neighbours() -> None:
    day = {"A": np.array([[20200109.0, 1, 1, 1, 1], [20200130, 1, 1, 1, 1]]),
           "B": np.array([[20200111.0, 1, 1, 1, 1], [20200227, 1, 1, 1, 1]])}  # fmt: skip
    assert r32.far_expiry(day, 20200109) == 20200130  # 11 Jan is within 3 days of the near expiry
    assert r32.far_expiry(day, 20200130) == 20200227
    assert r32.far_expiry(day, 20200227) is None


def test_atm_iv_recovers_the_volatility_it_was_priced_at() -> None:
    o = chain(101.0, 0.15, 0.32, [90.0, 95.0, 100.0, 105.0])
    assert r32.atm_mean_iv(o, 101.0, 0.15) == pytest.approx(0.32, abs=1e-3)
    o[(o[:, 0] == 100.0) & (o[:, 1] == 0.0), 4] = 0.0  # the 100 put did not trade
    assert r32.atm_mean_iv(o, 101.0, 0.15) == pytest.approx(0.32, abs=1e-3)  # falls back to 105 or 95
    assert math.isnan(r32.atm_mean_iv(o[:0], 101.0, 0.15))
    assert math.isnan(r32.atm_mean_iv(o, math.nan, 0.15))


def test_lowest_needs_four_times_k_and_takes_the_most_inverted() -> None:
    sl = {f"S{i}": 0.01 * i - 0.03 for i in range(8)}
    assert r32.lowest(sl, 2) == ["S0", "S1"]
    assert r32.lowest(sl, 3) is None


def test_bar() -> None:
    assert r32.N_TESTS32 == 96
    assert pytest.approx(0.05 / 96) == r32.ALPHA32
