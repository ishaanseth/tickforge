"""Round 34: Bank Nifty before RBI policy announcements."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r34  # noqa: E402


def page(items: list[tuple[str, str]]) -> str:
    return "".join(f'<tr><td class="tableheader"><b>{d}</b></td></tr><tr><td class="tableheader"><b>{t}</b></td></tr>'
                   for d, t in items)  # fmt: skip


def test_entries_and_which_titles_count() -> None:
    text = page([
        ("Feb 22, 2017", "Minutes of the Monetary Policy Committee"),
        ("Feb 10, 2017", "Sixth Bi-monthly Policy Statement for the year 2016-17"),
        ("Feb 08, 2017", "Sixth Bi-monthly Policy Statement for the year 2016-17"),
        ("Jan 28, 2008", "Macroeconomic and Monetary Developments - Third Quarter Review 2007-08"),
        ("Apr 17, 2020", "RBI Governor&#8217;s address to the media"),
        ("Apr 09, 2020", "Monetary Policy Report"),
    ])  # fmt: skip
    got = r34.entries(text)
    assert got[1] == (20170210, "Sixth Bi-monthly Policy Statement for the year 2016-17")
    assert [d for d, t in got if r34.counts(t)] == [20170210, 20170208]
    assert r34.merge([20170210, 20170208, 20161207, 20161215]) == [20161207, 20161215, 20170208]


def test_positions_end_at_the_last_close_before_the_announcement() -> None:
    dates = np.array([20240102, 20240103, 20240104, 20240105, 20240108, 20240109])
    # 5 Jan: hold over 4 Jan; 7 Jan (Sunday): hold over 5 Jan; 2 Jan: nothing before it
    assert r34.last_before(dates, [20240105, 20240107, 20240102]) == [2, 3]
    assert r34.positions(dates, [20240105], 1).tolist() == [0, 0, 1, 0, 0, 0]
    assert r34.positions(dates, [20240109], 2).tolist() == [0, 0, 0, 1, 1, 0]


def test_financial_year() -> None:
    assert r34.fiscal(20200327) == "2019-20"
    assert r34.fiscal(20200405) == "2020-21"


def test_bar() -> None:
    assert r34.N_TESTS34 == 98
    assert pytest.approx(0.05 / 98) == r34.ALPHA34
