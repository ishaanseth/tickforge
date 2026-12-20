"""Round 128: brokers' upgrades and downgrades in the news."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r128  # noqa: E402


def test_the_bar() -> None:
    assert r128.N_TESTS128 == 218
    assert abs(r128.ALPHA128 - 0.05 / 218) < 1e-12


def test_a_share_with_both_kinds_of_news_is_on_neither_side() -> None:
    news = r128.load_brokers(["UP\t20200110:2:0", "DOWN\t20200115:0:1", "BOTH\t20200105:1:0,20200120:0:1", ""])
    assert news["UP"] == [(20200110, 2, 0, 0)]
    assert r128.sides(news, 20200131, 30) == (["UP"], ["DOWN"])
    assert r128.sides(news, 20200118, 30) == (["BOTH", "UP"], ["DOWN"])  # BOTH's downgrade comes later
