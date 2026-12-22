"""Round 244: buying stock futures after news of a demerger."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r244  # noqa: E402


def test_the_bar() -> None:
    assert r244.N_TESTS244 == 334
    assert abs(r244.ALPHA244 - 0.05 / 334) < 1e-12


def test_the_book_buys() -> None:
    assert r120.IDEAS["demerge"] == (1, 1)


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.demerge("2015-07-01", "2021-01-01"), "20160630,20160728", 365)
    assert "BETWEEN 1 AND 365" in q
    assert "demerger" in q
    assert "hiving" in q
    assert "scrapped" in q
