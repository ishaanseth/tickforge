"""Round 216: timing the Nifty with the US credit."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r216  # noqa: E402


def test_the_bar() -> None:
    assert r216.N_TESTS216 == 306
    assert abs(r216.ALPHA216 - 0.05 / 306) < 1e-12


def test_readings_compare_three_months_back() -> None:
    vals = {1: (11, 1.0), 2: (12, 9.0), 3: (13, 9.0), 4: (14, 1.5), 5: (15, 8.0), 6: (16, math.nan)}
    reads = r216.readings216(vals)
    assert all(math.isnan(s) for _, s in reads[:3])
    assert reads[3] == (14, 1.0)  # 1.5 against 1.0
    assert reads[4] == (15, -1.0)  # 8.0 against 9.0
    assert math.isnan(reads[5][1])


def test_load_series_reads_adjusted_closes() -> None:
    if not (r216.DATA216 / "HYG.json").exists():
        pytest.skip("Yahoo files not downloaded")
    d, v = r216.load_series("HYG")
    assert (d[1:] > d[:-1]).all()
    assert (v > 0).all()
