"""Round 97: company news from GDELT."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r97  # noqa: E402


def test_the_bar() -> None:
    assert r97.N_TESTS97 == 184
    assert abs(r97.ALPHA97 - 0.05 / 184) < 1e-12


def test_tone_uses_days_before_the_signal() -> None:
    n = 400
    cnt, wt = np.full(n, 1.0), np.full(n, -1.0)  # one article a day with tone -1
    cnt[300], wt[300] = 9.0, 9.0 * 3.0  # day 300 (28 October 2015): 9 articles with tone 3
    assert abs(r97.tone_score(cnt, wt, 20151028)) < 1e-12  # day 300 is not over yet
    s = r97.tone_score(cnt, wt, 20151029)
    assert math.isclose(s, (29 * -1.0 + 27.0) / 38.0 - (-1.0))


def test_quiet_needs_a_name_seen_before() -> None:
    cnt = np.zeros(500)
    assert math.isnan(r97.quiet_score(cnt, 20160501))
    cnt[100] = 1.0
    assert math.isclose(r97.quiet_score(cnt, 20160501), 0.0)
