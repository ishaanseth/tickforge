"""Round 217: selling stock futures after news of a top officer or director leaving."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r217  # noqa: E402


def test_the_bar() -> None:
    assert r217.N_TESTS217 == 307
    assert abs(r217.ALPHA217 - 0.05 / 307) < 1e-12


def test_the_book_sells() -> None:
    assert r120.IDEAS["departure"] == (1, -1)


def test_load_exits() -> None:
    news = r217.load_exits(["ABC\t20200101:2,20200105:1", ""])
    assert news == {"ABC": [(20200101, 2, 0, 0), (20200105, 1, 0, 0)]}


def test_query_dates_and_words() -> None:
    q = gdeltbq.exits("2016-04-01", "2021-01-01")
    assert "TIMESTAMP('2016-04-01')" in q
    assert "TIMESTAMP('2021-01-01')" in q
    assert "resignation" in q
    assert "cabinet" in q
