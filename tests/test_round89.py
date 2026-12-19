"""Round 89: last fortnight's winners, held for a month."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r78  # noqa: E402
import r89  # noqa: E402


def test_the_score_sums_the_last_ten_days_and_needs_them_all() -> None:
    n = 12
    ret = np.full((n, 2), 0.01)
    ret[5, 1] = np.nan
    p = r78.Panel(np.arange(n), ["A", "B"], ret, np.zeros(n), np.zeros(n, dtype=bool))
    idea = r89.make_idea(p)
    c = r10.Ctx10(np.arange(20300101, 20300101 + n), [{} for _ in range(n)], {}, {}, np.zeros(n), expiries=[0])
    h = r10.Here(c, 11, 20300201)
    assert math.isclose(idea.score(h, "A", {}), 0.10)
    assert math.isnan(idea.score(h, "B", {}))
    assert r89.N_TESTS89 == 173
