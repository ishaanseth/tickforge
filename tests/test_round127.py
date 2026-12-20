"""Round 127: order wins in the news."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r120  # noqa: E402
import r127  # noqa: E402


def test_the_bar() -> None:
    assert r127.N_TESTS127 == 217
    assert abs(r127.ALPHA127 - 0.05 / 217) < 1e-12


def test_orders_load_into_round_120s_layout() -> None:
    news = r127.load_orders(["BEL\t20200101:2,20200125:1", ""])
    assert news["BEL"] == [(20200101, 2, 0, 0), (20200125, 1, 0, 0)]
    assert r120.flagged(news, 1, 20200131, 30) == ["BEL"]
    assert r120.flagged(news, 1, 20200125, 20) == []  # the signal day itself is not counted
    assert r120.IDEAS["order_wins"] == (1, 1)
