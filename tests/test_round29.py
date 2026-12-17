"""Round 29: stock futures rollover against its usual, on round 10's long-short book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r29  # noqa: E402

DAYS = [20200101, 20200102, 20200103, 20200104]


def ctx(oi: dict[str, list[tuple[float, float]]]) -> r10.Ctx10:
    """Each day is an expiry; each stock has (expiring OI, later OI) per day."""
    fut = []
    for i, d in enumerate(DAYS):
        day = {}
        for s, rows in oi.items():
            near, later = rows[i]
            day[s] = np.array([[d, 100.0, 100.0, 1.0, near], [d + 30, 101.0, 101.0, 1.0, later]])
        fut.append(day)
    return r10.Ctx10(np.array(DAYS), fut, {}, {}, np.zeros(len(DAYS)), expiries=[0, 1, 2, 3])


def test_rollover_is_the_later_share_of_open_interest() -> None:
    c = ctx({"A": [(30.0, 70.0)] * 4, "B": [(0.0, 0.0)] * 4})
    assert r29.rollover(c, 0, "A") == pytest.approx(0.7)
    assert math.isnan(r29.rollover(c, 0, "B"))
    assert math.isnan(r29.rollover(c, 0, "C"))


def test_score_against_the_expiries_before(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r29, "HISTORY", 2)
    c = ctx({"A": [(50.0, 50.0), (40.0, 60.0), (20.0, 80.0), (90.0, 10.0)], "B": [(1.0, 1.0), (0.0, 0.0)] * 2})
    h = r10.Here(c, 3, 20200204)
    assert r29.rollover_rise(h, "A", {"side": "high"}) == pytest.approx(0.1 - 0.7)  # days 1 and 2 before
    assert r29.rollover_rise(h, "A", {"side": "low"}) == pytest.approx(0.6)
    assert math.isnan(r29.rollover_rise(h, "B", {"side": "high"}))  # day 1 had no open interest
    assert math.isnan(r29.rollover_rise(r10.Here(c, 1, 20200202), "A", {"side": "high"}))  # 1 expiry before


def test_bar() -> None:
    assert r29.N_TESTS29 == 93
    assert r29.ALPHA29 == 0.05 / 93
