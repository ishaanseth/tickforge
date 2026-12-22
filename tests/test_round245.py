"""Round 245: selling stock futures after news of a default or insolvency."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r245  # noqa: E402


def test_the_bar() -> None:
    assert r245.N_TESTS245 == 335
    assert abs(r245.ALPHA245 - 0.05 / 335) < 1e-12


def test_the_book_sells() -> None:
    assert r120.IDEAS["insolv"] == (1, -1)


def test_flags_query() -> None:
    q = gdeltbq.event_flags(gdeltbq.insolv("2015-07-01", "2021-01-01"), "20160630,20160728", 365)
    assert "BETWEEN 1 AND 365" in q
    assert "insolvency" in q
    assert "nclt" in q
    assert "averted" in q
