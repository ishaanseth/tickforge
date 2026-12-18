"""Round 54: the dividend month premium on stock futures."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r54  # noqa: E402


def test_parse_dividends_uses_exchange_time_zone() -> None:
    obj = {
        "chart": {
            "result": [
                {
                    "meta": {"gmtoffset": 19800},
                    "events": {
                        "dividends": {
                            "a": {"amount": 2.5, "date": 1690170300},  # 2023-07-24 03:45 UTC, 09:15 IST
                            "b": {"amount": 0.0, "date": 1700000000},
                        }
                    },
                }
            ]
        }
    }
    assert r54.parse_dividends(obj) == [20230724]


def test_no_history_is_none_and_no_dividends_is_empty() -> None:
    assert r54.parse_dividends({}) is None
    assert r54.parse_dividends({"chart": {"result": [{"meta": {}}]}}) == []


def test_expected_payers_by_window_a_year_earlier() -> None:
    divs = {"A": [20220801], "B": [20210805, 20220810], "C": [20220901], "D": [], "E": None}
    assert r54.expected(divs, 20230728, 20230831, "last_year") == {"A", "B"}
    assert r54.expected(divs, 20230728, 20230831, "two_years") == {"B"}


def test_bar() -> None:
    assert r54.N_TESTS54 == 118
    assert r54.ALPHA54 < 0.000425
