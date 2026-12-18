"""Round 33: Nifty before US Federal Reserve announcements."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r33  # noqa: E402


def test_historical_pages_keep_only_scheduled_meetings() -> None:
    heads = [
        "January 28-29 Meeting - 2003",
        "March 25 Conference Call - 2003",
        "July 31-August 1  Meeting - 2012",
        "Jan/Feb 31-1 Meeting - 2017",
        "March 2 (unscheduled) Meeting - 2020",
        "March 17-18 (cancelled) Meeting - 2020",
        "March 19 (notation vote) - 2020",
        "December 14 Meeting - 2010",
    ]
    text = "".join(f'<h5 class="panel-heading">{h}</h5>' for h in heads)
    assert r33.parse_historical(text) == [20030129, 20120801, 20170201, 20101214]


def test_calendar_page_takes_the_last_day_and_skips_votes() -> None:
    def item(mon: str, day: str) -> str:
        return (f'<div class="fomc-meeting__month col-xs-5"><strong>{mon}</strong></div>'
                f'<div class="fomc-meeting__date col-xs-4">{day}</div>')  # fmt: skip

    text = (
        "<h4>2025 FOMC Meetings</h4>" + item("January", "28-29") + item("August", "22 (notation vote)")
        + item("December", "9-10*") + "<h4>2024 FOMC Meetings</h4>" + item("Apr/May", "30-1")
    )  # fmt: skip
    assert r33.parse_calendar(text) == [20250129, 20251210, 20240501]


def test_positions_end_on_the_last_indian_day_on_or_before_the_announcement() -> None:
    dates = np.array([20240102, 20240103, 20240104, 20240105, 20240108, 20240109, 20240110])
    # 4 Jan is a trading day; 7 Jan is a Sunday, so its Indian day is Friday 5 Jan; 20 Jan is too far
    ann = [20240104, 20240107, 20240120]
    assert r33.event_days(dates, ann) == [2, 3]
    assert r33.positions(dates, ann, 1).tolist() == [0, 0, 1, 1, 0, 0, 0]
    assert r33.positions(dates, [20240109], 2).tolist() == [0, 0, 0, 0, 1, 1, 0]
    assert r33.positions(dates, [20240102], 1).tolist() == [0] * 7  # no close before the first day


def test_bar() -> None:
    assert r33.N_TESTS33 == 97
    assert pytest.approx(0.05 / 97) == r33.ALPHA33
