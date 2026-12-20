"""Round 106: selling index straddles over weekends."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r106  # noqa: E402


def test_the_bar() -> None:
    assert r106.N_TESTS106 == 193
    assert abs(r106.ALPHA106 - 0.05 / 193) < 1e-12


def test_long_nights_span_three_calendar_days() -> None:
    assert r106.long_night(20190111, 20190114)  # Friday to Monday
    assert not r106.long_night(20190114, 20190115)
    assert r106.long_night(20190103, 20190106)
