"""Round 108: dividend growth."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r108  # noqa: E402


def test_the_bar() -> None:
    assert r108.N_TESTS108 == 195
    assert abs(r108.ALPHA108 - 0.05 / 195) < 1e-12


def test_growth_compares_the_last_year_with_the_year_before() -> None:
    divs = [(20180701, 2.0), (20190115, 1.0), (20190701, 4.0)]
    assert math.isclose(r108.growth(divs, 20190801), 5.0 / 2.0 - 1.0)  # 2019-01-15 is under a year old
    assert math.isclose(r108.growth(divs, 20200801), -1.0)  # nothing paid in the last year
    assert math.isnan(r108.growth(divs, 20180801))  # nothing paid in the year before
