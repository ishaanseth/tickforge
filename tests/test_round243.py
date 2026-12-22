"""Round 243: selling stock futures after news of an acquisition."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r243  # noqa: E402


def test_the_bar() -> None:
    assert r243.N_TESTS243 == 333
    assert abs(r243.ALPHA243 - 0.05 / 333) < 1e-12


def test_the_book_sells() -> None:
    assert r120.IDEAS["acquire"] == (1, -1)


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.acquire("2015-07-01", "2021-01-01"), "20160630,20160728", 365)
    assert "BETWEEN 1 AND 365" in q
    assert "takeover" in q
    assert "rumour" in q
    assert "court" in q
