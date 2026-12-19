"""Round 83: shares new to the F&O segment."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r83  # noqa: E402


def test_entrants_are_first_seen_after_march_2010_and_within_the_window() -> None:
    days = np.array([20100104, 20100405, 20100715, 20101001])
    fut = [{"OLD": np.zeros((1, 5))}, {"OLD": np.zeros((1, 5)), "NEW": np.zeros((1, 5))},
           {"OLD": np.zeros((1, 5)), "NEW": np.zeros((1, 5)), "NEW2": np.zeros((1, 5))}, {}]  # fmt: skip
    c = r10.Ctx10(days, fut, {}, {}, np.zeros(4), expiries=[0, 1, 2, 3])
    ent = r83.entry_days(c)
    assert ent == {"NEW": 1, "NEW2": 2}
    p = r10.Period10(signal=3, entry=3, exit=3, expiry=20101028, month=201010)
    assert r83.entrants(c, ent, p, 3) == ["NEW2"]
    assert r83.entrants(c, ent, p, 6) == ["NEW", "NEW2"]
    assert r83.N_TESTS83 == 164


def test_months_back_crosses_the_year() -> None:
    assert r83.months_back(20110215, 3) == 20101115
