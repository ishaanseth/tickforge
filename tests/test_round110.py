"""Round 110: credit-rating news."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r110  # noqa: E402


def test_the_bar() -> None:
    assert r110.N_TESTS110 == 197
    assert abs(r110.ALPHA110 - 0.05 / 197) < 1e-12


def test_tone_weights_articles_over_the_thirty_days_before() -> None:
    news = r110.load_news(["ABC\t20200101:1:-4.00,20200120:3:2.00,20200131:5:9.00"])
    rows = news["ABC"]
    assert math.isclose(r110.rating_tone(rows, 20200131), (-4 + 6) / 4)  # the day itself is not counted
    assert math.isclose(r110.rating_tone(rows, 20200201), (6 + 45) / 8)  # 1 January is now 31 days back
    assert math.isnan(r110.rating_tone(rows, 20200401))
