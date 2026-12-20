"""Round 139: the Nifty after low tail risk."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r139  # noqa: E402


def test_the_bar() -> None:
    assert r139.N_TESTS139 == 229
    assert abs(r139.ALPHA139 - 0.05 / 229) < 1e-12


def test_readings_are_reversed_and_unknowns_kept() -> None:
    out = r139.reversed_reads([(20200131, 1.0), (20200228, -1.0), (20200331, math.nan)])
    assert out[:2] == [(20200131, -1.0), (20200228, 1.0)]
    assert math.isnan(out[2][1])
