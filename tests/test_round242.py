"""Round 242: dividend increase news, held for six months or a year."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r242  # noqa: E402


def test_the_bar() -> None:
    assert r242.N_TESTS242 == 332
    assert abs(r242.ALPHA242 - 0.05 / 332) < 1e-12


def test_the_book_buys() -> None:
    assert r120.IDEAS["divhike"] == (1, 1)


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.divhike("2015-07-01", "2021-01-01"), "20160630,20160728", 365)
    assert "BETWEEN 1 AND 365" in q
    assert "dividend" in q
    assert "special" in q
    assert "ddt" in q
