"""Round 248: selling stock straddles only outside results months."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r225  # noqa: E402
import r248  # noqa: E402


def test_the_bar() -> None:
    assert r248.N_TESTS248 == 338
    assert abs(r248.ALPHA248 - 0.05 / 338) < 1e-12


def test_the_grid() -> None:
    assert r248.LAGS == (364, 91)
    assert r248.K == 50


def test_due_shares_are_the_ones_dropped() -> None:
    days = {"AAA": [20190115], "BBB": [20190601]}
    assert r225.due(days, 364, 20200101, 20200131) == ["AAA"]
    assert r225.due(days, 91, 20190801, 20190905) == ["BBB"]
