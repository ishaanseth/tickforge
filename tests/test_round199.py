"""Round 199: round 198's market breadth with a 5,000 share-day floor."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r199  # noqa: E402


def test_the_bar_and_floor() -> None:
    assert r199.N_TESTS199 == 289
    assert abs(r199.ALPHA199 - 0.05 / 289) < 1e-12
    assert r199.MIN_SHARE_DAYS == 5_000


def test_readings_broad_above_the_median() -> None:
    vals = {200000 + m: (20000000 + m, 0.1) for m in range(1, 25)}
    vals[200025] = (20000025, 0.1)
    vals[200026] = (20000026, 0.3)
    reads = dict(r199.readings199(vals))
    assert math.isnan(reads[20000001])
    assert reads[20000025] == -1.0
    assert reads[20000026] == 1.0
