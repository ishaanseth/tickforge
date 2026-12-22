"""Round 241: buying stock futures after news of a dividend increase."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r241  # noqa: E402


def test_the_bar() -> None:
    assert r241.N_TESTS241 == 331
    assert abs(r241.ALPHA241 - 0.05 / 331) < 1e-12


def test_the_book_buys() -> None:
    assert r120.IDEAS["divhike"] == (1, 1)


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.divhike("2016-03-01", "2021-01-01"), "20160630,20160728", 120)
    assert "BETWEEN 1 AND 120" in q
    assert "dividend" in q
    assert "special" in q
    assert "ddt" in q
