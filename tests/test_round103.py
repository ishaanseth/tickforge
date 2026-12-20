"""Round 103: high dividend yield."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r103  # noqa: E402


def test_the_bar() -> None:
    assert r103.N_TESTS103 == 190
    assert abs(r103.ALPHA103 - 0.05 / 190) < 1e-12


def _series() -> tuple[np.ndarray, np.ndarray, list[tuple[int, float]]]:
    d = np.array([20200102, 20200103, 20210104])
    cl = np.array([100.0, 100.0, 50.0])
    return d, cl, [(20190601, 3.0), (20191215, 2.0), (20200103, 1.0)]


def test_yield_sums_the_last_year_and_counts_the_ex_date() -> None:
    assert math.isclose(r103.dividend_yield(_series(), 20200103), 0.06)


def test_yield_drops_old_dividends_and_stale_prices() -> None:
    assert math.isnan(r103.dividend_yield(_series(), 20210104))  # the last dividend is over a year old
    assert math.isnan(r103.dividend_yield(_series(), 20200120))
    assert math.isnan(r103.dividend_yield(_series(), 20200101))


def test_parse_reads_yahoo_layout() -> None:
    obj = {"chart": {"result": [{"meta": {"gmtoffset": 19800}, "timestamp": [1577937600],
                                 "indicators": {"quote": [{"open": [1.0], "high": [1.0], "low": [1.0],
                                                           "close": [10.0], "volume": [1]}]},
                                 "events": {"dividends": {"x": {"amount": 2.5, "date": 1577937600}}}}]}}  # fmt: skip
    got = r103.parse(obj)
    assert got is not None
    assert got[2] == [(20200102, 2.5)]
    assert r103.parse({"chart": {"result": []}}) is None
