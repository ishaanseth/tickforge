"""Round 10: stock futures and options from NSE's F&O files, corporate actions, option-implied signals, the book."""

from __future__ import annotations

import math
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402

OLD_HEAD = "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP,"  # noqa: E501
NEW_HEAD = "TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4"  # noqa: E501


def old_row(inst: str, sym: str, exp: str, k: float, typ: str, close: float, traded: int, oi: int) -> str:
    return f"{inst},{sym},{exp},{k},{typ},1,1,1,{close},{close},{traded},1,{oi},0,28-JUN-2018,"


def new_row(inst: str, sym: str, exp: str, act: str, k: str, typ: str, close: float, traded: int, oi: int) -> str:
    return (
        f"2025-07-31,2025-07-31,FO,NSE,{inst},1,,{sym},,{exp},{act},{k},{typ},x,1,1,1,{close},1,1,1,{close},{oi},0,"
        f"{traded},1,1,F1,500,,,,,"
    )


def test_parse_old_format_keeps_stock_futures_and_next_expiry_options_on_an_expiry_day() -> None:
    rows = [OLD_HEAD]
    for i in range(r10.MIN_EXPIRING):
        rows.append(old_row("FUTSTK", f"S{i}", "28-Jun-2018", 0, "XX", 100, 5, 10))
        rows.append(old_row("FUTSTK", f"S{i}", "26-Jul-2018", 0, "XX", 101, 5, 20))
    rows += [
        old_row("FUTIDX", "NIFTY", "26-Jul-2018", 0, "XX", 10000, 5, 10),
        old_row("OPTSTK", "S0", "26-Jul-2018", 100, "CE", 3, 7, 40),
        old_row("OPTSTK", "S0", "26-Jul-2018", 95, "PE", 1, 0, 30),
        old_row("OPTSTK", "S0", "30-Aug-2018", 100, "CE", 5, 7, 40),
    ]
    fut, opt = r10.parse10("\n".join(rows), 20180628)
    assert "NIFTY" not in fut
    assert len(fut) == r10.MIN_EXPIRING
    assert fut["S0"].tolist() == [[20180628, 100, 100, 5, 10], [20180726, 101, 101, 5, 20]]
    assert opt["S0"].tolist() == [[100, 1, 3, 7, 40], [95, 0, 1, 0, 30]]  # August options dropped
    _, none = r10.parse10("\n".join(rows[:5] + rows[-3:]), 20180628)  # too few expiring futures
    assert none == {}


def test_parse_new_format_uses_the_actual_expiry() -> None:
    text = "\n".join(
        [
            NEW_HEAD,
            new_row("STF", "RELIANCE", "2025-08-28", "2025-08-26", "", "", 1393.9, 100, 500),
            new_row("IDF", "NIFTY", "2025-08-28", "2025-08-28", "", "", 24000, 100, 500),
            new_row("STO", "RELIANCE", "2025-08-28", "2025-08-26", "1400", "CE", 20, 3, 9),
        ]
    )
    fut, opt = r10.parse10(text, 20250731)
    assert list(fut) == ["RELIANCE"]
    assert fut["RELIANCE"][0, 0] == 20250826
    assert opt == {}  # not an expiry day


DAYS = [20200102, 20200103, 20200106, 20200107, 20200108, 20200109, 20200110]
EXPS = (20200103, 20200109, 20200130)


def ctx(px: dict[str, list[float]], cash: dict[str, list[float]] | None = None) -> r10.Ctx10:
    """Stocks whose period contract (expiring 9 Jan) has the given closes; 3 Jan and 9 Jan are expiries."""
    fut: list[dict[str, np.ndarray]] = []
    for i, d in enumerate(DAYS):
        day = {}
        for s, p in px.items():
            rows = [[e, p[i] * (1 + 0.001 * k), p[i] * (1 + 0.001 * k), 5.0, 100.0 + i] for k, e in enumerate(EXPS)]
            day[s] = np.array([r for r in rows if r[0] >= d])
        fut.append(day)
    pad = [f"X{k}" for k in range(r10.MIN_EXPIRING)]
    for i in (1, 5):
        for s in pad:
            fut[i][s] = np.array([[DAYS[i], 1.0, 1.0, 1.0, 1.0]])
    c = {s: np.array(v) for s, v in (cash or {}).items()}
    return r10.Ctx10(np.array(DAYS), fut, {}, c, np.zeros(len(DAYS)))


def test_expiries_and_periods() -> None:
    c = ctx({"A": [100.0] * 7})
    assert c.expiries == [1, 5]
    ps = r10.periods10(c)
    assert ps == [r10.Period10(signal=1, entry=2, exit=5, expiry=20200109, month=202001)]


def test_corporate_action_uses_the_share_return_and_unmatched_big_moves_are_zeroed() -> None:
    nan = math.nan
    px = {
        "A": [100.0, 100, 100, 50, 51, 51, 51],
        "B": [100.0, 100, 100, 70, 70, 70, 70],
        "C": [100.0, 100, 100, 101, 102, 103, 103],
    }
    cash = {"A": [nan, nan, nan, 0.0, 0.02, 0.0, 0.0]}  # A split 2-for-1 on the 7th, then rose 2%
    c = ctx(px, cash)
    mv = r10.stock_moves(c, r10.periods10(c))
    got = mv.ret[202001]
    assert got["A"] == pytest.approx(0.02)
    assert got["B"] == 0.0  # a 30% fall with no share to check against
    assert got["C"] == pytest.approx(0.03)
    assert mv.replaced == 1
    assert mv.zeroed == 1
    assert mv.position_days == 9
    assert mv.unmatched_days == 6


def test_implied_volatility_round_trips_and_rejects_prices_below_intrinsic() -> None:
    for call in (True, False):
        p = r10.b76_one(100.0, 95.0, 0.4, 0.1, call)
        assert r10.iv_one(p, 100.0, 95.0, 0.1, call) == pytest.approx(0.4, abs=1e-6)
    assert math.isnan(r10.iv_one(4.0, 100.0, 95.0, 0.1, True))


Vol = Callable[[float, bool], float]


def option_chain(f: float, t: float, vol: Vol) -> np.ndarray:
    rows = []
    for k in (80.0, 90.0, 95.0, 100.0, 105.0, 110.0):
        for call in (True, False):
            rows.append([k, float(call), r10.b76_one(f, k, vol(k, call), t, call), 3.0, 10.0 if call else 20.0])
    return np.array(rows)


def with_options(c: r10.Ctx10, sym: str, vol: Vol) -> r10.Ctx10:
    f = r10.price(r10.contract(c.fut[1][sym], 20200109))
    t = 6 / 365
    c.opt = {1: {sym: option_chain(f, t, vol)}}
    return c


def test_iv_spread_skew_and_put_call_ratio() -> None:
    c = with_options(ctx({"A": [100.0] * 7}), "A", lambda k, call: 0.30 if call else 0.25)
    h = r10.Here(c, 1, 20200109)
    assert r10.iv_spread(h, "A", {}) == pytest.approx(0.05, abs=1e-4)
    c2 = with_options(ctx({"A": [100.0] * 7}), "A", lambda k, call: 0.25 if call else 0.25 + (100 - k) / 50)
    h2 = r10.Here(c2, 1, 20200109)
    f = r10.price(r10.contract(c2.fut[1]["A"], 20200109))
    put_k = min((80.0, 90.0, 95.0), key=lambda k: (abs(k / f - 0.95), k))
    assert r10.skew(h2, "A", {}) == pytest.approx(-(100 - put_k) / 50, abs=1e-4)  # long low skew
    assert r10.pcr(h, "A", {"side": "high"}) == pytest.approx(2.0)
    assert r10.pcr(h, "A", {"side": "low"}) == pytest.approx(-2.0)


def test_oi_buildup_needs_rising_open_interest() -> None:
    c = ctx({"A": [90.0, 100.0, 100, 100, 100, 100, 100]})
    h = r10.Here(c, 1, 20200109)
    assert r10.oi_buildup(h, "A", {"days": 1}) == pytest.approx(100 / 90 - 1)
    c.fut[1]["A"][:, 4] = 1.0  # open interest fell
    assert math.isnan(r10.oi_buildup(h, "A", {"days": 1}))
    assert math.isnan(r10.oi_buildup(h, "A", {"days": 5}))  # not enough history


def test_calendar_spread_direction() -> None:
    c = ctx({"A": [100.0] * 7})
    h = r10.Here(c, 1, 20200109)
    hi = r10.calendar_spread(h, "A", {"side": "high"})
    assert hi > 0
    assert r10.calendar_spread(h, "A", {"side": "low"}) == -hi


def test_long_short_needs_enough_stocks_and_breaks_ties_by_symbol() -> None:
    sc = {f"S{i:02d}": float(i // 2) for i in range(8)}
    held = dict.fromkeys(sc, 0.0)
    assert r10.long_short10(sc, held, 2) == (["S06", "S07"], ["S00", "S01"])
    assert r10.long_short10(sc, held, 3) is None
    assert r10.long_short10(sc, {"S00": 0.0}, 1) is None


def test_book_charges_both_sides_and_doubles_costs() -> None:
    px = {f"S{i}": [100.0, 100, 100, 100] + [110.0 if i < 2 else 100.0] * 3 for i in range(8)}
    c = ctx(px)
    ps = r10.periods10(c)
    mv = r10.stock_moves(c, ps)
    idea = r10.Idea10(lambda h, s, q: -float(s[1:]), r10.grid(n=(2,)))
    r = r10.run10(c, ps, mv, idea, {"n": 2})
    cost = r10.side_cost10()
    assert r.net[0] == pytest.approx(0.10 - 2 * cost)  # S0 and S1 score highest, are bought and rise 10%
    assert r.long[0] == pytest.approx(0.10 - cost)
    assert r.short[0] == pytest.approx(-cost)
    r2 = r10.run10(replace(c, cost_scale=2.0), ps, mv, idea, {"n": 2})
    assert r2.net[0] == pytest.approx(0.10 - 4 * cost)


def test_no_look_ahead_in_any_signal() -> None:
    px = {f"S{i}": [100.0 + i, 101 + i, 102, 103, 104, 105, 106] for i in range(6)}
    base = with_options(ctx(px), "S0", lambda k, call: 0.3)
    later = with_options(ctx(px), "S0", lambda k, call: 0.3)
    for i in range(2, 7):
        for s in px:
            later.fut[i][s][:, 1:] *= 3.0
    p = r10.periods10(base)[0]
    for idea in r10.IDEAS10.values():
        for q in idea.grid:
            assert r10.scores(base, p, idea, q) == r10.scores(later, p, idea, q)


def test_share_returns_follow_the_column_each_day_names() -> None:
    src = np.array([20200102, 20200103, 20200106, 20200107])
    ret = np.array([[0.0, 0.0], [0.01, 0.5], [0.02, 0.03], [0.04, 0.05]])
    days = np.array([20200102, 20200103, 20200107])  # 6 Jan has no F&O file
    cols = {"OLD": np.array([0, 0, -1]), "NEW": np.array([-1, -1, 1])}  # renamed between the 3rd and the 7th
    out = r10.by_day_symbol(days, src, ret, cols)
    assert out["OLD"][1] == pytest.approx(0.01)
    assert math.isnan(out["OLD"][2])
    assert out["NEW"][2] == pytest.approx(1.03 * 1.05 - 1)  # compounded over the missing day
