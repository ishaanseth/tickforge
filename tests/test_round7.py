"""Round 7: reading both NSE bhavcopy formats, choosing contracts and strikes, option charges and hedging."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common as c  # noqa: E402
import r7  # noqa: E402

OLD = """INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP,
FUTIDX,NIFTY,28-Jan-2010,0,XX,1,1,1,5200,5200,10,1,1,1,04-JAN-2010,
OPTIDX,NIFTY,28-Jan-2010,5200,CE,1,1,1,120.5,120.5,300,1,1,1,04-JAN-2010,
OPTIDX,NIFTY,28-Jan-2010,5200,PE,1,1,1,98,98,250,1,1,1,04-JAN-2010,
OPTIDX,NIFTY,28-Jan-2010,5300,CE,1,1,1,70,70,0,1,1,1,04-JAN-2010,
OPTIDX,BANKNIFTY,28-Jan-2010,9000,CE,1,1,1,70,70,5,1,1,1,04-JAN-2010,
"""  # noqa: E501

NEW = """TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4
2024-07-08,2024-07-08,FO,NSE,IDO,1,,NIFTY,,2024-07-25,2024-07-25,24300,CE,x,1,1,1,210.5,1,1,24320,1,1,1,1000,1,1,F1,25,,,,,
2024-07-08,2024-07-08,FO,NSE,IDO,1,,NIFTY,,2024-07-11,2024-07-11,24300,PE,x,1,1,1,90,1,1,24320,1,1,1,1000,1,1,F1,25,,,,,
2024-07-08,2024-07-08,FO,NSE,IDF,1,,NIFTY,,2024-07-25,2024-07-25,,,x,1,1,1,24400,1,1,24320,1,1,1,1000,1,1,F1,25,,,,,
"""  # noqa: E501


def test_parse_old_format() -> None:
    out = r7.parse_bhav(OLD)
    assert out == [r7.Opt(20100128, 5200.0, "CE", 120.5), r7.Opt(20100128, 5200.0, "PE", 98.0)]


def test_parse_new_format() -> None:
    out = r7.parse_bhav(NEW)
    assert out == [r7.Opt(20240725, 24300.0, "CE", 210.5), r7.Opt(20240711, 24300.0, "PE", 90.0)]


def test_urls_switch_format() -> None:
    assert r7.urls(20100104)[0].endswith("/DERIVATIVES/2010/JAN/fo04JAN2010bhav.csv.zip")
    assert r7.urls(20240708)[0].endswith("BhavCopy_NSE_FO_0_0_0_20240708_F_0000.csv.zip")


def test_monthly_contract_is_the_latest_expiry_in_the_month() -> None:
    opts = [r7.Opt(20240711, 100, "CE", 1), r7.Opt(20240725, 100, "CE", 2), r7.Opt(20240801, 100, "CE", 3)]
    assert [o.expiry for o in r7.chain(opts, 202407)] == [20240725]


def test_straddle_strike_needs_both_legs() -> None:
    ch = [r7.Opt(1, 100, "CE", 5), r7.Opt(1, 100, "PE", 4), r7.Opt(1, 110, "CE", 2)]
    pair = r7.straddle_strike(ch, 108.0)
    assert pair is not None
    assert pair[0].strike == 100


def test_leg_costs() -> None:
    o = r7.Opt(1, 100, "PE", 200.0)
    fees = (0.0003553 * 200 + 1e-6 * 200 + 20 / 75) * 1.18
    assert r7.leg_cost(o, "sell", 150.0) == pytest.approx(0.0015 * 200 + fees + 2.0)
    assert r7.leg_cost(o, "buy", 50.0) == pytest.approx(0.00003 * 200 + fees + 2.0 + 0.0015 * 50)
    cheap = r7.Opt(1, 100, "CE", 10.0)
    assert r7.leg_cost(cheap, "sell", 0.0) == pytest.approx(
        0.0015 * 10 + (0.0003553 * 10 + 1e-5 + 20 / 75) * 1.18 + 0.5
    )


def test_short_straddle_pnl() -> None:
    call, put = r7.Opt(1, 100, "CE", 5.0), r7.Opt(1, 100, "PE", 4.0)
    got = r7.legs_pnl([(call, "sell"), (put, "sell")], 103.0)
    costs = r7.leg_cost(call, "sell", 103.0) + r7.leg_cost(put, "sell", 103.0)
    assert got == pytest.approx(9.0 - 3.0 - costs)


def test_implied_vol_round_trip() -> None:
    price, delta = r7.b76(20000.0, 20100.0, 0.15, 30 / 365)
    assert 0 < delta < 1
    assert r7.implied_vol(price, 20000.0, 20100.0, 30 / 365) == pytest.approx(0.15, abs=1e-6)


def weekdays(start: date, n: int) -> np.ndarray:
    out: list[int] = []
    d = start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(c.to_int(d))
        d += timedelta(days=1)
    return np.array(out, dtype=np.int64)


def market(seed: int = 1, n: int = 300, after: int | None = None) -> c.Mkt:
    rng = np.random.default_rng(seed)
    dates = weekdays(date(2015, 1, 1), n)
    cl = 8000 * np.cumprod(1 + rng.normal(0, 0.01, n))
    if after is not None:
        cl[after + 1 :] = cl[after] * np.cumprod(1 + np.random.default_rng(seed + 9).normal(0, 0.01, n - after - 1))
    vix = (dates, cl * 0 + 15.0, cl * 0 + 15.0)
    empty = (dates, cl * np.nan, cl * np.nan)
    return c.assemble("nifty", (dates, cl.copy(), cl.copy()), set(), (dates - 1, cl, cl), vix, empty)


def test_periods_enter_after_expiry_or_ten_days_before() -> None:
    m = market()
    e = [int(x) for x in m.expiry]
    after, before = r7.periods(m, "after"), r7.periods(m, "before")
    assert (after[0].entry, after[0].expiry) == (e[0] + 1, e[1])
    assert (before[0].entry, before[0].expiry) == (e[1] - 10, e[1])


def book_for(m: c.Mkt) -> r7.Book:
    book: r7.Book = {}
    for p in r7.periods(m, "after"):
        s = float(m.close[p.entry])
        k = round(s / 50) * 50
        exp = int(m.dates[p.expiry])
        book[int(m.dates[p.entry])] = [
            r7.Opt(exp, k + dk, t, 150.0 + abs(dk) * 0.1) for dk in range(-800, 801, 50) for t in ("CE", "PE")
        ]
    return book


def test_returns_use_only_the_entry_prices_and_the_expiry_close() -> None:
    m = market()
    ctx = r7.Ctx(m, book_for(m))
    p = r7.periods(m, "after")[2]
    s, settle = float(m.close[p.entry]), float(m.close[p.expiry])
    k = round(s / 50) * 50
    call, put = r7.Opt(int(m.dates[p.expiry]), k, "CE", 150.0), r7.Opt(int(m.dates[p.expiry]), k, "PE", 150.0)
    want = r7.legs_pnl([(call, "sell"), (put, "sell")], settle) / s
    assert r7.straddle(ctx, p, {"when": "after"}) == pytest.approx(want)
    moved = m.close.copy()
    moved[p.entry + 1 : p.expiry] *= 1.05
    m2 = c.Mkt(**{**m.__dict__, "close": moved})
    assert r7.straddle(r7.Ctx(m2, ctx.book), p, {"when": "after"}) == pytest.approx(want)


def test_timing_signal_uses_nothing_after_entry() -> None:
    p = r7.periods(market(), "after")[5]
    a, b = market(), market(after=p.entry)
    for r in (1.0, 1.2):
        out_a = r7.timed_straddle(r7.Ctx(a, book_for(a)), p, {"r": r, "when": "after"})
        out_b = r7.timed_straddle(r7.Ctx(b, book_for(a)), p, {"r": r, "when": "after"})
        assert (out_a == 0.0) == (out_b == 0.0)


def test_delta_hedge_is_flat_when_price_never_moves() -> None:
    m = market()
    flat = np.full(len(m.close), 8000.0)
    m2 = c.Mkt(**{**m.__dict__, "close": flat})
    p = r7.periods(m2, "after")[1]
    pnl = r7.hedge_pnl(m2, p, 8000.0, 300.0, "daily", 0.0)
    days = (c.to_date(int(m2.dates[p.expiry])) - c.to_date(int(m2.dates[p.entry]))).days
    assert abs(pnl) <= 8000.0 * 0.05 * days / 365  # with no move and no costs only the futures carry remains
