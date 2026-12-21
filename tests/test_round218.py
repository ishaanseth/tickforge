"""Round 218: selling stock futures after news of capacity expansion."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r218  # noqa: E402


def test_the_bar() -> None:
    assert r218.N_TESTS218 == 308
    assert abs(r218.ALPHA218 - 0.05 / 308) < 1e-12


def test_the_book_sells() -> None:
    assert r120.IDEAS["capex"] == (1, -1)


def test_flags_become_dated_articles() -> None:
    news = r218.load_flags(["20200130\tABC:2,M&M:30", "20200227\tABC:30", ""])
    assert news["ABC"] == [(20200128, 1, 0, 0)]  # both flags point to the same article
    assert news["M&M"] == [(20191231, 1, 0, 0)]
    assert r120.flagged(news, 1, 20200130, 30) == ["ABC", "M&M"]
    assert r120.flagged(news, 1, 20200130, 29) == ["ABC"]


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.capex("2016-04-01", "2021-01-01"), "20160630,20160728", 60)
    assert "BETWEEN 1 AND 60" in q
    assert "capacity" in q
    assert "daily AS" not in q
