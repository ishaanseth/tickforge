"""Round 214: timing the Nifty with the US yield curve."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r214  # noqa: E402


def test_the_bar() -> None:
    assert r214.N_TESTS214 == 304
    assert abs(r214.ALPHA214 - 0.05 / 304) < 1e-12


def test_latest_before_skips_the_same_day_and_stale_closes() -> None:
    d = np.array([20200101, 20200102, 20200110])
    c = np.array([1.0, 2.0, np.nan])
    assert r214.latest_before(d, c, 20200102) == 1.0  # the same date is not before
    assert r214.latest_before(d, c, 20200109) == 2.0
    assert math.isnan(r214.latest_before(d, c, 20200111))  # 9 days old


def test_readings_steep_above_median(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(r214, "HISTORY", 2)
    monkeypatch.setattr(r214, "MIN_HISTORY", 2)
    reads = r214.readings214({1: (11, 1.0), 2: (12, 3.0), 3: (13, 2.5), 4: (14, 2.0)})
    assert math.isnan(reads[1][1])
    assert reads[2] == (13, 1.0)
    assert reads[3] == (14, -1.0)
