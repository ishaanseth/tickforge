"""Round 51: selling index options on their last day."""

from __future__ import annotations

import importlib
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))
sys.path.insert(0, str(ROOT / "tests"))

import r7  # noqa: E402
import r9  # noqa: E402
import r51  # noqa: E402

_r7t: Any = importlib.import_module("test_round7")


def opt(expiry: int, k: float = 100.0, kind: str = "CE", close: float = 1.0) -> r7.Opt:
    return r7.Opt(expiry, k, kind, close)


def setup(n: int = 80) -> tuple[Any, list[int], dict[int, dict[str, list[r7.Opt]]]]:
    m = _r7t.market(seed=3, n=n)
    d = [int(x) for x in m.dates]
    ex = [d[4], d[9], d[10], d[30]]  # a week, a one-day gap, then four weeks
    book: dict[int, dict[str, list[r7.Opt]]] = {}
    for i, day in enumerate(d):
        live = [e for e in ex if e >= day]
        k = round(float(m.close[i]))
        book[day] = {"NIFTY": [opt(e, k, kind, 5.0) for e in live for kind in ("CE", "PE")], "BANKNIFTY": []}
    return m, d, book


def test_one_trade_a_week_entered_the_day_before_expiry() -> None:
    m, d, book = setup()
    days = r51.last_days(m, book, "NIFTY")
    assert [(x.entry, x.expiry, x.expiry_date) for x in days] == [(8, 9, d[9]), (9, 10, d[10])]
    assert all(x.contract == x.expiry_date for x in days)


def test_the_trade_is_premium_less_settlement_less_costs() -> None:
    m, d, book = setup()
    x = r51.last_days(m, book, "NIFTY")[0]
    opts = book[d[x.entry]]["NIFTY"]
    spot, settle = float(m.close[x.entry]), float(m.close[x.expiry])
    call, put = r7.straddle_strike([o for o in opts if o.expiry == x.expiry_date], spot) or (None, None)
    assert call is not None
    assert put is not None
    want = sum(
        o.close - r7.intrinsic(o, settle) - r9.leg_cost9(o, "sell", settle, r9.LOT["NIFTY"]) for o in (call, put)
    )
    assert r51.sell_last_day(m, "NIFTY", opts, x) == pytest.approx(want / spot)
    gross = r51.sell_last_day(m, "NIFTY", opts, x, scale=0.0)
    assert gross == pytest.approx((10.0 - abs(settle - call.strike)) / spot)
    assert r51.sell_last_day(m, "NIFTY", None, x) is None
    close = m.close.copy()
    close[x.expiry] = np.nan
    assert r51.sell_last_day(replace(m, close=close), "NIFTY", opts, x) is None


def test_weeks_add_up_within_a_month_and_both_averages() -> None:
    m, d, book = setup()
    c = r9.Ctx9({"NIFTY": m, "BANKNIFTY": m}, {k: {**v, "BANKNIFTY": v["NIFTY"]} for k, v in book.items()})
    _, r, priced, skipped = r51.run51(c, "NIFTY", 0, 99999999)
    xs = [r51.sell_last_day(m, "NIFTY", book[d[x.entry]]["NIFTY"], x) for x in r51.last_days(m, book, "NIFTY")]
    assert (priced, skipped) == (2, 0)
    assert float(r.sum()) == pytest.approx(sum(v for v in xs if v is not None))
    both = r51.series51(c, "both", 0, 99999999)
    bank = r51.run51(c, "BANKNIFTY", 0, 99999999)[1]  # the same prices, Bank Nifty's lot for brokerage
    assert both[1] == pytest.approx((r + bank) / 2)
    assert (both[2], both[3]) == (4, 0)


def test_bar() -> None:
    assert r51.N_TESTS51 == 115
    assert pytest.approx(0.05 / 115) == r51.ALPHA51
    assert r51.GRID51 == ("NIFTY", "BANKNIFTY", "both")
