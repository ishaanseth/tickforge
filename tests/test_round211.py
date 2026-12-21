"""Round 211: timing the Nifty with the tone of all quarterly-results news."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import gdeltbq  # noqa: E402
import r211  # noqa: E402


def test_the_bar() -> None:
    assert r211.N_TESTS211 == 301
    assert abs(r211.ALPHA211 - 0.05 / 301) < 1e-12


def test_market_tone_window_and_weights(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(r211, "MIN_ARTICLES", 2)
    tone = {"A": [(20200101, 1, 5.0), (20200301, 3, 1.0)], "B": [(20200330, 1, -3.0), (20200331, 9, 9.0)]}
    # day 20200331: window is 2020-01-01 (90 days before) to 2020-03-30; the day itself is left out
    assert math.isclose(r211.market_tone(tone, 20200331), (5.0 + 3.0 - 3.0) / 5)
    monkeypatch.setattr(r211, "MIN_ARTICLES", 6)
    assert math.isnan(r211.market_tone(tone, 20200331))


def test_readings_go_long_after_weak_news(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(r211, "HISTORY", 3)
    monkeypatch.setattr(r211, "MIN_HISTORY", 3)
    vals = {1: (11, 1.0), 2: (12, 2.0), 3: (13, 3.0), 4: (14, 5.0), 5: (15, 0.5)}
    reads = r211.readings211(vals)
    assert all(math.isnan(s) for _, s in reads[:3])
    assert reads[3] == (14, -1.0)
    assert reads[4] == (15, 1.0)


def test_load_market() -> None:
    m = r211.load_market(["20210129\t200\t300.0", "20210226\t5\t1.0", ""])
    assert m[20210129] == 1.5
    assert math.isnan(m[20210226])


def test_results_market_query() -> None:
    q = gdeltbq.results_market("2020-10-01", "2026-12-01", "20210129,20210226")
    assert "TIMESTAMP('2020-10-01')" in q
    assert "INTERVAL 90 DAY" in q
    assert "daily AS" not in q
