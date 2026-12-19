"""Round 93: following foreign investors' monthly flows."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r93  # noqa: E402

PAGE = (
    "<td>Monthly FPI Net Investments (Calendar Year - 2026)</td><td>Calendar Year</td><td>INR Crores</td>"
    "<td>January</td><td>-35962</td><td>-7308</td><td>February</td><td>22,615</td><td>5380</td>"
    "<td>December **</td><td>30684</td><td>-1825</td>"
)


def test_parse_takes_the_equity_column_of_each_month() -> None:
    p = r93.parse93(PAGE.replace("Calendar Year</td><td>INR", "Calendar Year INR").replace("</td><td>", " "), 2026)
    assert p == {202601: -35962.0, 202602: 22615.0, 202612: 30684.0}
    assert r93.parse93(PAGE, 2025) == {}
    assert r93.N_TESTS93 == 177


def test_a_month_is_read_on_the_third_fo_day_of_the_next() -> None:
    days = np.array([20260202, 20260203, 20260204, 20260205, 20260302, 20260303])
    sig, read = r93.signal(days, {202601: 10.0, 202602: -5.0}, "above_zero")
    assert read.tolist() == [False, False, True, False, False, False]  # March has only 2 days here
    assert sig[2] == 1.0
    assert r93.N_TESTS93 == 177
