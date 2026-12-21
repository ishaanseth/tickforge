"""Round 210: selling stock futures after equity-raising news."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r120  # noqa: E402
import r210  # noqa: E402


def test_the_bar() -> None:
    assert r210.N_TESTS210 == 300
    assert abs(r210.ALPHA210 - 0.05 / 300) < 1e-12


def test_the_book_sells() -> None:
    assert r120.IDEAS["equity_raise"] == (1, -1)


def test_load_raises() -> None:
    news = r210.load_raises(["ABC\t20200101:2,20200105:1", ""])
    assert news == {"ABC": [(20200101, 2, 0, 0), (20200105, 1, 0, 0)]}


def test_query_dates_and_words() -> None:
    q = gdeltbq.raises("2016-04-01", "2021-01-01")
    assert "TIMESTAMP('2016-04-01')" in q
    assert "TIMESTAMP('2021-01-01')" in q
    assert "qip|qips" in q
    assert "debentures" in q
