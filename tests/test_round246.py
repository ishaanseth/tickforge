"""Round 246: buying stock futures after news of a stock split or bonus issue."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r246  # noqa: E402


def test_the_bar() -> None:
    assert r246.N_TESTS246 == 336
    assert abs(r246.ALPHA246 - 0.05 / 336) < 1e-12


def test_the_book_buys() -> None:
    assert r120.IDEAS["split"] == (1, 1)


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.split("2015-07-01", "2021-01-01"), "20160630,20160728", 365)
    assert "BETWEEN 1 AND 365" in q
    assert "subdivision" in q
    assert "bonus" in q
    assert "salaries" in q
