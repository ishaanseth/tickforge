"""Round 113: implied volatility against its own year."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r113  # noqa: E402


def test_the_bar() -> None:
    assert r113.N_TESTS113 == 200
    assert abs(r113.ALPHA113 - 0.05 / 200) < 1e-12


def test_rank_within_the_year_needs_150_values() -> None:
    past = [0.2] * 100 + [0.4] * 60 + [math.nan] * 90
    assert math.isclose(r113.iv_rank(0.3, past), 100 / 160)
    assert math.isnan(r113.iv_rank(0.3, past[:149]))
    assert math.isnan(r113.iv_rank(math.nan, past))
