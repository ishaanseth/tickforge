"""Round 13: round 12's straddles re-hedged weekly or not at all."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r12  # noqa: E402
import r13  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402
from tests.test_round12 import opts  # noqa: E402


def test_week_last_marks_each_weeks_last_day() -> None:
    days = np.array([20200102, 20200103, 20200106, 20200107, 20200110, 20200113, 20200120])
    assert r12.week_last(days) == [False, True, False, False, True, True, True]


def moving() -> tuple[r12.Trade, r12.Trade, r12.Trade, r12.Trade, r12.Trade]:
    c = ctx({"A": [100.0, 100, 100, 104, 108, 108, 108]})
    p = r12.periods12(c)[0]
    book = {p.month: {"entry": {"A": opts([(100, 1, 3, 3, 5), (100, 0, 3, 3, 5)])}, "exit": {}}}
    got = [r12.straddle(c, book, "A", p, True, r12.Costs(), h) for h in ("daily", "weekly", "none")]
    free = [r12.straddle(c, book, "A", p, True, r12.Costs(0.0), h) for h in ("daily", "weekly")]
    d, w, n = got
    fd, fw = free
    assert d is not None
    assert w is not None
    assert n is not None
    assert fd is not None
    assert fw is not None
    return d, w, n, fd, fw


def test_no_hedge_has_no_hedge_profit_or_cost() -> None:
    d, _, n, _, _ = moving()
    assert n.hedge == 0.0
    assert n.legs == d.legs  # the option legs do not depend on the hedge


def test_weekly_hedge_is_set_once_inside_one_week() -> None:
    d, w, _, fd, fw = moving()
    # entry 6 Jan, exit 8 Jan: one week, so the hedge is set at entry, held, and closed at exit
    f0, f1 = 100.1, 108.108  # the 9 Jan contract is 0.1% above the listed closes
    delta = fw.hedge * f0 / (f1 - f0)  # one position held throughout
    assert 0 < delta < 1
    assert fd.hedge != pytest.approx(fw.hedge)  # the daily hedge re-set on 7 Jan
    assert w.hedge < fw.hedge  # costs on the one opening and one closing trade
    assert fw.hedge - w.hedge < fd.hedge - d.hedge  # fewer trades cost less


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 71) == r13.ALPHA13
    assert sum(len(i.grid) for i in r13.IDEAS13.values()) == 8
    assert {q["hedge"] for i in r13.IDEAS13.values() for q in i.grid} == {"weekly", "none"}
    st = {"mean_month": 0.01, "years_up": 4, "years": 6, "p_one_sided": 0.0007}
    assert r12.passes12(st, r13.ALPHA13)
    assert not r12.passes12({**st, "p_one_sided": 0.00071}, r13.ALPHA13)
