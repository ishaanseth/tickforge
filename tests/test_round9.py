"""Round 9: reading Nifty and Bank Nifty options, real expiries, weekly periods, and round 7's hedge reused."""

from __future__ import annotations

import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))
sys.path.insert(0, str(ROOT / "tests"))

import importlib  # noqa: E402
from typing import Any  # noqa: E402

import r5common as c  # noqa: E402
import r7  # noqa: E402
import r9  # noqa: E402

_r7t: Any = importlib.import_module("test_round7")
OLD: str = _r7t.OLD
NEW: str = _r7t.NEW


def market(seed: int = 1, n: int = 300) -> c.Mkt:
    out: c.Mkt = _r7t.market(seed=seed, n=n)
    return out


def test_parse_keeps_nifty_and_bank_nifty_options_that_traded() -> None:
    old = r9.parse_fo(OLD)
    assert [(o.strike, o.kind) for o in old["NIFTY"]] == [(5200.0, "CE"), (5200.0, "PE")]
    assert [(o.strike, o.close) for o in old["BANKNIFTY"]] == [(9000.0, 70.0)]
    new = r9.parse_fo(NEW)
    assert [o.expiry for o in new["NIFTY"]] == [20240725, 20240711]
    assert new["BANKNIFTY"] == []


def opt(expiry: int, k: float = 100.0, kind: str = "CE", close: float = 1.0) -> r7.Opt:
    return r7.Opt(expiry, k, kind, close)


def test_only_expiries_that_traded_on_their_own_day_count() -> None:
    book = {
        20240104: {"NIFTY": [opt(20240104), opt(20240111), opt(20240125)], "BANKNIFTY": []},
        20240111: {"NIFTY": [opt(20240111), opt(20240125)], "BANKNIFTY": []},
        20240124: {"NIFTY": [opt(20240130)], "BANKNIFTY": []},  # a contract later moved to another day
        20240130: {"NIFTY": [opt(20240130)], "BANKNIFTY": []},
    }
    assert r9.real_expiries(book, "NIFTY") == [20240104, 20240111, 20240130]


def test_weekly_periods_enter_after_the_previous_expiry_and_skip_long_gaps() -> None:
    m = market(n=80)
    d = [int(x) for x in m.dates]
    ex = [d[4], d[9], d[10], d[30]]  # a week, then a one-day gap, then four weeks
    weekly = r9.make_periods(m, ex, weekly=True)
    assert [(p.entry, p.expiry) for p in weekly] == [
        (5, 9)
    ]  # the one-day period has no room; the long gap is not weekly
    monthly = r9.make_periods(m, ex, weekly=False)
    assert [(p.entry, p.expiry) for p in monthly] == [(5, 9), (11, 30)]


def test_hedge_matches_round_seven() -> None:
    m = market(seed=3)
    p = r7.periods(m, "after")[2]
    k = float(round(m.close[p.entry] / 50) * 50)
    a = r7.hedge_pnl(m, p, k, 320.0, "daily", 1.0)
    b = r9.hedge9(m, "nifty", p.entry, p.expiry, k, 320.0, 1.0)
    assert b == pytest.approx(a, rel=1e-12)


def test_hedged_straddle_matches_round_seven() -> None:
    m = market(seed=4)
    p = r7.periods(m, "after")[1]
    spot = float(m.close[p.entry])
    k = float(round(spot / 50) * 50)
    month = int(m.dates[p.expiry]) // 100
    exp = int(m.dates[p.expiry])
    opts = [r7.Opt(exp, k, "CE", 150.0), r7.Opt(exp, k, "PE", 140.0), r7.Opt(exp, k + 50, "CE", 110.0)]
    ctx = r7.Ctx(m, {int(m.dates[p.entry]): opts})
    a = r7.hedged_straddle(ctx, p, {"every": "daily", "when": "after"})
    assert month == exp // 100
    b = r9.hedged_straddle9(m, "NIFTY", opts, r9.Period9(p.entry, p.expiry, exp))
    assert b == pytest.approx(a, rel=1e-12)


def test_a_missing_close_skips_the_period() -> None:
    m = market(seed=5)
    p = r7.periods(m, "after")[1]
    exp = int(m.dates[p.expiry])
    spot = float(m.close[p.entry])
    k = float(round(spot / 50) * 50)
    opts = [r7.Opt(exp, k, "CE", 150.0), r7.Opt(exp, k, "PE", 140.0)]
    close = m.close.copy()
    close[p.entry + 2] = np.nan
    m2 = c.Mkt(**{**m.__dict__, "close": close})
    assert r9.hedged_straddle9(m2, "NIFTY", opts, r9.Period9(p.entry, p.expiry, exp)) is None


def test_bank_nifty_brokerage_uses_its_lot() -> None:
    o = opt(20240125, close=200.0)
    nifty = r9.leg_cost9(o, "sell", 0.0, r9.LOT["NIFTY"])
    bank = r9.leg_cost9(o, "sell", 0.0, r9.LOT["BANKNIFTY"])
    assert bank - nifty == pytest.approx((20 / 30 - 20 / 75) * 1.18)
    assert nifty == pytest.approx(r7.leg_cost(o, "sell", 0.0))


def test_all_three_averages_the_series_present_each_month() -> None:
    a = (np.array([201606, 201607]), np.array([0.01, 0.02]))
    b = (np.array([201607, 201608]), np.array([0.04, -0.01]))
    ms, r = r9.combine([a, b], 201606, 201612)
    assert ms.tolist() == [201606, 201607, 201608]
    assert r.tolist() == pytest.approx([0.01, 0.03, -0.01])


def test_weekly_returns_add_up_within_a_month() -> None:
    m = market(seed=6, n=60)
    d = [int(x) for x in m.dates]
    ex = [d[3], d[8], d[13]]
    book = {}
    for e in ex:
        book[e] = {"NIFTY": [r7.Opt(e, 8000.0, "CE", 1.0)], "BANKNIFTY": []}
    for a, b in pairwise(ex):
        entry = d[d.index(a) + 1]
        spot = float(m.close[d.index(a) + 1])
        k = float(round(spot / 50) * 50)
        book.setdefault(entry, {"NIFTY": [], "BANKNIFTY": []})["NIFTY"] += [
            r7.Opt(b, k, "CE", 60.0),
            r7.Opt(b, k, "PE", 60.0),
        ]
    ctx = r9.Ctx9({"NIFTY": m, "BANKNIFTY": m}, book)
    t = r9.Test9("NIFTY", True, 0, 99999999)
    _, r, priced, skipped = r9.run9(ctx, t)
    assert priced == 2
    assert skipped == 0
    each = [r9.hedged_straddle9(m, "NIFTY", book[int(m.dates[p.entry])]["NIFTY"], p) for p in r9.periods_for(ctx, t)]
    assert float(r.sum()) == pytest.approx(sum(x for x in each if x is not None))


def test_monthly_periods_follow_the_contract_listed_on_the_entry_day() -> None:
    """A weekly moved into the month by a holiday is not the monthly; a monthly moved a day early still is."""
    m = market(n=120)
    d = [int(x) for x in m.dates]
    month = sorted({x // 100 for x in d})
    a = max(x for x in d if x // 100 == month[0])  # first month's last day: a monthly expiry
    b_listed = max(x for x in d if x // 100 == month[1])  # next monthly as listed on the entry day
    b_real = d[d.index(b_listed) - 1]  # but it expired a day early (a holiday)
    stray = max(x for x in d if x // 100 == month[1] and x < b_real and x > d[d.index(a) + 5])
    book: dict[int, dict[str, list[r7.Opt]]] = {x: {"NIFTY": [], "BANKNIFTY": []} for x in d}
    entry = d[d.index(a) + 1]
    book[entry]["NIFTY"] = [opt(b_listed), opt(d[d.index(a) + 5])]
    real = [a, d[d.index(a) + 5], stray, b_real]
    ps = r9.monthly_periods(m, book, "NIFTY", real)
    assert ps[0].entry == d.index(a) + 1
    assert ps[0].expiry_date == b_real
    assert ps[0].contract == b_listed


def test_a_re_dated_weekly_is_priced_from_its_listed_date() -> None:
    opts = [opt(20230629), opt(20230706)]
    assert r9.listed_near(opts, 20230628) == 20230629
    assert r9.listed_near(opts, 20230620) is None
