"""Round 92: futures open interest against share trading."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r92  # noqa: E402


def test_the_score_is_minus_log_open_interest_value_over_share_trading() -> None:
    days = np.arange(20300101, 20300121)
    fut = [{"A": np.array([[20300125.0, 100.0, 100.0, 5.0, 1000.0], [20300225.0, 101.0, 101.0, 5.0, 1000.0]])}
           for _ in days]  # fmt: skip
    c = r10.Ctx10(days, fut, {}, {}, np.zeros(20), expiries=[0])
    h = r10.Here(c, 19, 20300125)
    idea = r92.make_idea({"A": np.full(20, 50000.0)}, days)
    assert math.isclose(idea.score(h, "A", {}), -math.log(2000 * 100 / 50000))
    assert r92.N_TESTS92 == 176
