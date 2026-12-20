"""Round 130: bonus issues and stock splits in the news."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r120  # noqa: E402
import r130  # noqa: E402


def test_the_bar() -> None:
    assert r130.N_TESTS130 == 220
    assert abs(r130.ALPHA130 - 0.05 / 220) < 1e-12


def test_news_loads_into_round_120s_layout() -> None:
    news = r130.load_corpact(["WIPRO\t20190115:9,20190118:20", ""])
    assert news["WIPRO"] == [(20190115, 9, 0, 0), (20190118, 20, 0, 0)]
    assert r120.flagged(news, 1, 20190131, 30) == ["WIPRO"]
    assert r120.flagged(news, 1, 20190118, 2) == []  # the signal day itself is not counted
    assert r120.IDEAS["bonus_split"] == (1, 1)
