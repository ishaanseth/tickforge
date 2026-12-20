"""Round 120: promoter deals and buybacks in the news."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r120  # noqa: E402


def test_the_bar() -> None:
    assert r120.N_TESTS120 == 209
    assert abs(r120.ALPHA120 - 0.05 / 209) < 1e-12


def test_flagged_uses_whole_days_before_the_signal() -> None:
    news = r120.load_news(["ABC\t20200101:1:0:0,20200125:0:2:1", "XYZ\t20200130:0:0:3", ""])
    assert r120.flagged(news, 1, 20200131, 30) == ["ABC"]  # 30 days back reaches 1 January
    assert r120.flagged(news, 1, 20200131, 29) == []
    assert r120.flagged(news, 3, 20200131, 30) == ["ABC", "XYZ"]
    assert r120.flagged(news, 3, 20200130, 30) == ["ABC"]  # the signal day itself is not counted


def test_sides() -> None:
    assert r120.IDEAS["promoter_buying"][1] == 1
    assert r120.IDEAS["buyback"][1] == 1
    assert r120.IDEAS["promoter_selling"][1] == -1
