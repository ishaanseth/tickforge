"""Round 165: timing the Nifty with policy uncertainty in the news."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r165  # noqa: E402


def test_the_bar() -> None:
    assert r165.N_TESTS165 == 255
    assert abs(r165.ALPHA165 - 0.05 / 255) < 1e-12


def test_epu_share_leaves_out_the_last_day_and_untagged_months() -> None:
    counts = {20170101: (8000, 80), 20170102: (4000, 80), 20170131: (9000, 900)}
    assert math.isclose(r165.epu_share(counts, 201701, 20170131), 160 / 12000)
    assert math.isnan(r165.epu_share(counts, 201701, 20170102))  # too few articles
    assert math.isnan(r165.epu_share({20151001: (50000, 0)}, 201510, 20151030))


def test_readings_need_twelve_months() -> None:
    vals = {201600 + m: (20160100 + m, float(m)) for m in range(1, 13)}
    vals[201701] = (20170131, 100.0)
    reads = r165.readings165(vals)
    assert all(math.isnan(s) for _, s in reads[:12])
    assert reads[12] == (20170131, 1.0)
