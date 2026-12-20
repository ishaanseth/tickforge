"""Round 99: big moves with and without news."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r99  # noqa: E402


def test_the_bar() -> None:
    assert r99.N_TESTS99 == 186
    assert abs(r99.ALPHA99 - 0.05 / 186) < 1e-12


def test_news_flag() -> None:
    cnt = np.zeros(800)
    assert math.isnan(r99.news_flag(cnt, 20161231))  # no article in the year before
    cnt[300:700] = 1.0  # one article a day: every 30-day block has 30
    assert r99.news_flag(cnt, 20161231) == -1.0  # 30 is not above the median of 30
    cnt[700 - 5 : 700] = 3.0  # more news in the last days before the signal (day 700 is 1 December 2016)
    assert r99.news_flag(cnt, 20161201) == 1.0
