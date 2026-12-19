"""Round 87: rollover and build-up in each stock future."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r87  # noqa: E402

E0, E1 = 20300101, 20300201


def _ctx() -> r10.Ctx10:
    days = np.array([E0, 20300131, E1])
    fut = [
        {"A": np.array([[E1, 100.0, 100.0, 5, 1000.0]])},
        {"A": np.array([[E1, 110.0, 110.0, 5, 400.0], [20300301, 111.0, 111.0, 5, 600.0]])},
        {"A": np.array([[E1, 112.0, 112.0, 5, 100.0], [20300301, 113.0, 113.0, 5, 1900.0]])},
    ]
    return r10.Ctx10(days, fut, {}, {}, np.zeros(3), expiries=[0, 2])


def test_signed_rollover_reads_the_day_before_expiry() -> None:
    h = r10.Here(_ctx(), 2, 20300301)
    assert math.isclose(r87.signed_rollover(h, "A", {}), 0.6)  # 600 of 1000 rolled, price rose
    assert r87.N_TESTS87 == 171


def test_signed_buildup_keeps_only_rising_open_interest() -> None:
    h = r10.Here(_ctx(), 2, 20300301)
    assert math.isclose(r87.signed_buildup(h, "A", {}), math.log(2000 / 1000))
