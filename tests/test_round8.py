"""Round 8: reading NSE's share price and delivery files, the stock universe, signals and the book."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common as c  # noqa: E402
import r8  # noqa: E402

OLD_NO_ISIN = """SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,
AAA,EQ,10,11,9,10.5,10.5,10,100,1050,1-OCT-2007,
AAA,BL,10,11,9,10.5,10.5,10,100,1050,1-OCT-2007,
BBB,BE,5,5,5,5,5,4.8,10,50,1-OCT-2007,
CCC,EQ,0,0,0,0,0,7,0,0,1-OCT-2007,
"""

OLD_ISIN = """SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,
AAA,EQ,10,11,9,11,11,10.5,100,1100,4-JAN-2011,5,INE000A01011,
"""

NEW = """TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4
2024-07-08,2024-07-08,CM,NSE,STK,1,INE000A01011,AAA,EQ,,,,,x,1,1,1,120,1,100,,1,,,10,1200,1,F1,1,,,,,
2024-07-08,2024-07-08,CM,NSE,STK,2,INE000B01011,BBB,GS,,,,,x,1,1,1,99,1,99,,1,,,10,990,1,F1,1,,,,,
"""  # noqa: E501

MTO = """Security Wise Delivery Position - Compulsory Rolling Settlement
10,MTO,01102007,273293596,0001087
Trade Date <01-OCT-2007>,Settlement Type <N>,Settlement No <2007187>,Settlement Date <04-OCT-2007>
Record Type,Sr No,Name of Security,Quantity Traded,Deliverable Quantity(gross across client level),% of Deliverable Quantity to Traded Quantity
20,1,AAA,EQ,1000,250,25.00
20,2,BBB,BE,10,10,100.00
20,3,ZZZ,EQ,0,0,0
"""  # noqa: E501


def test_parse_old_format_without_isin() -> None:
    rows = r8.parse_cm(OLD_NO_ISIN)
    assert [(r.symbol, r.series, r.isin, r.close, r.prev) for r in rows] == [
        ("AAA", "EQ", "", 10.5, 10.0),
        ("BBB", "BE", "", 5.0, 4.8),
    ]


def test_parse_old_format_with_isin_and_new_format() -> None:
    assert [(r.isin, r.close, r.value) for r in r8.parse_cm(OLD_ISIN)] == [("INE000A01011", 11.0, 1100.0)]
    assert [(r.isin, r.symbol, r.close, r.prev) for r in r8.parse_cm(NEW)] == [("INE000A01011", "AAA", 120.0, 100.0)]


def test_parse_delivery_share_from_quantities() -> None:
    assert r8.parse_mto(MTO) == {("AAA", "EQ"): 0.25, ("BBB", "BE"): 1.0}


def test_costs_at_2026_rates() -> None:
    buy, sell = r8.stock_costs()
    fees = (0.0000297 + 1e-6) * 1.18
    assert buy == pytest.approx(0.001 + 0.00015 + fees + 0.001)
    assert sell == pytest.approx(0.001 + fees + 0.001)
    assert r8.stock_costs(2.0)[0] == pytest.approx(2 * buy)


def test_big_moves_are_data_errors() -> None:
    out = r8.clean_returns(np.array([150.0, 104.0, 50.0]), np.array([100.0, 100.0, 100.0]))
    assert out.tolist() == pytest.approx([0.0, 0.04, 0.0])


def nifty_for(dates: np.ndarray) -> c.Mkt:
    n = len(dates)
    z = np.zeros(n)
    return c.Mkt("nifty", dates, 100 + z, z, z, z, np.ones(n), z, np.array([n - 1]), z, z, z, z)


def test_assemble_links_early_symbols_to_their_later_isin() -> None:
    dates = np.array([20071001, 20110104, 20240708])
    days = [r8.parse_cm(OLD_NO_ISIN), r8.parse_cm(OLD_ISIN), r8.parse_cm(NEW)]
    mtos = [r8.parse_mto(MTO), None, None]
    p = r8.assemble(dates, days, mtos, nifty_for(dates))
    assert p.isin == ["INE000A01011", "SYM:BBB"]
    assert p.close[:, 0].tolist() == [10.5, 11.0, 120.0]
    assert p.ret[2, 0] == pytest.approx(0.2)
    assert p.deliv[0].tolist() == pytest.approx([0.25, 1.0])
    assert p.eq[0].tolist() == [True, False]
    assert p.expiry.tolist() == [2]
    assert p.big_moves == 0


def toy(rets: np.ndarray, value: np.ndarray | None = None, mkt: np.ndarray | None = None) -> r8.Panel:
    """A panel of len(rets) business days from 2008, prices built from the returns."""
    n, m = rets.shape
    d = np.datetime64("2008-01-01") + np.arange(n * 2)
    d = d[np.is_busday(d)][:n]
    dates = np.array([int(str(x).replace("-", "")) for x in d])
    close = 100.0 * np.cumprod(1.0 + np.nan_to_num(rets), axis=0)
    close[~np.isfinite(rets)] = np.nan
    val = np.ones((n, m), np.float32) if value is None else value.astype(np.float32)
    mk = np.zeros(n) if mkt is None else mkt
    return r8.Panel(
        dates,
        [f"INE{j:03d}" for j in range(m)],
        close,
        rets.astype(np.float32),
        val,
        np.isfinite(rets),
        np.full((n, m), 0.5, np.float32),
        np.ones(n, bool),
        mk,
        mk,
        np.zeros(0, np.int64),
    )


def test_universe_needs_history_and_ranks_by_traded_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r8, "UNIVERSE", 2)
    rng = np.random.default_rng(0)
    rets = rng.normal(0, 0.01, (300, 4))
    rets[:100, 3] = np.nan  # too little history
    value = np.tile([1.0, 3.0, 2.0, 9.0], (300, 1))
    p = toy(rets, value)
    s = r8.signals(p)
    t = int(s.me[-1])
    assert r8.eligible(p, s, t).tolist() == [1, 2]
    p.isin[1] = "INF000A01011"  # an exchange-traded fund, not a company's shares
    assert r8.eligible(p, r8.signals(p), t).tolist() == [0, 2]


def test_pick_breaks_ties_by_isin() -> None:
    score = np.array([1.0, 2.0, 2.0, np.nan, 0.5])
    assert r8.pick(score, np.array([0, 1, 2, 3, 4]), 2).tolist() == [1, 2]
    assert r8.pick(score, np.array([0, 2, 3, 4]), 2).tolist() == [0, 2]


def test_momentum_leaves_out_the_latest_month() -> None:
    rng = np.random.default_rng(1)
    rets = rng.normal(0, 0.01, (400, 3))
    p = toy(rets)
    s = r8.signals(p)
    t = int(s.me[-1])
    before = r8.momentum(p, s, t, {"lookback": 6})
    rets2 = rets.copy()
    rets2[int(s.me[-2]) + 1 : t + 1] += 0.05
    p2 = toy(rets2)
    assert r8.momentum(p2, r8.signals(p2), t, {"lookback": 6}) == pytest.approx(before)


def test_no_signal_looks_ahead() -> None:
    rng = np.random.default_rng(2)
    rets = rng.normal(0, 0.02, (420, 5))
    p = toy(rets)
    s = r8.signals(p)
    t = int(s.me[-3])
    later = rets.copy()
    later[t + 1 :] = rng.normal(0, 0.05, later[t + 1 :].shape)
    p2 = toy(later)
    p2.deliv[t + 1 :] = 0.9
    s2 = r8.signals(p2)
    assert r8.eligible(p, s, t).tolist() == r8.eligible(p2, s2, t).tolist()
    for idea in r8.IDEAS8.values():
        for q in idea.grid:
            a, b = idea.score(p, s, t, q), idea.score(p2, s2, t, q)
            assert np.allclose(a, b, equal_nan=True)


def test_near_high_uses_split_adjusted_prices() -> None:
    rets = np.full((300, 1), 0.001)
    p = toy(rets)
    p.close[200:] /= 2.0  # a 2-for-1 split: the file's previous close is adjusted, so returns do not move
    s = r8.signals(p)
    assert r8.near_high(p, s, 299, {})[0] == pytest.approx(1.0)


def test_book_earns_the_stock_less_the_market_and_charges_costs() -> None:
    n = 60
    rets = np.full((n, 2), 0.01)
    mkt = np.full(n, 0.01)
    p = toy(rets, mkt=mkt)
    bk = r8.book8(p, {9: np.array([0])})
    buy, _ = r8.stock_costs()
    _, fsell = c.side_costs("nifty")
    assert np.isnan(bk.ret[:10]).all()
    assert bk.ret[10] == pytest.approx(-(buy + fsell))
    assert bk.ret[11:] == pytest.approx(np.zeros(n - 11), abs=1e-8)  # stock and short futures move together
    assert bk.held == pytest.approx(1.0)


def test_book_does_not_count_futures_carry_as_a_gain() -> None:
    """A basket that moves exactly with spot Nifty earns nothing over cash, whatever the futures carry."""
    n = 60
    spot = np.full(n, 0.01)
    p = replace(toy(np.full((n, 1), 0.01), mkt=spot), cost_scale=0.0)
    p = replace(p, mkt=spot - 0.05 / 250)  # futures' excess return is spot less carry
    bk = r8.book8(p, {9: np.array([0])})
    assert bk.ret[11:] == pytest.approx(np.zeros(n - 11), abs=1e-8)


def test_book_drifts_between_rebalances() -> None:
    rets = np.zeros((30, 2))
    rets[11:, 0] = 0.02  # stock 0 rises, stock 1 flat
    p = replace(toy(rets), cost_scale=0.0)
    bk = r8.book8(p, {9: np.array([0, 1])})
    w0 = 0.5 * 1.02**4 / (0.5 * 1.02**4 + 0.5)  # weight of stock 0 after four up days
    assert bk.ret[15] == pytest.approx(w0 * 0.02)


def test_book_books_a_delisting_loss() -> None:
    rets = np.zeros((40, 1))
    rets[15:, 0] = np.nan  # last traded on day 14
    p = replace(toy(rets), cost_scale=0.0)
    bk = r8.book8(p, {9: np.array([0])})
    assert bk.ret[15:20].tolist() == [0.0] * 5
    assert bk.ret[20] == pytest.approx(-0.30)
    assert bk.delisted == 1


def test_parse_yahoo_split_events() -> None:
    obj = {
        "chart": {
            "result": [
                {
                    "meta": {"gmtoffset": 19800},
                    "events": {
                        "splits": {
                            "1": {"date": 1308800700, "numerator": 10, "denominator": 1},  # 23 Jun 2011, 09:15 IST
                            "2": {"date": 1400000000, "numerator": 1, "denominator": 1},
                        }
                    },
                }
            ]
        }
    }
    assert r8.parse_splits(obj) == [(20110623, 10.0)]
    assert r8.parse_splits({"chart": {"result": None}}) == []


def test_splits_adjust_the_previous_close_near_yahoos_date() -> None:
    dates = np.array([20110620, 20110621, 20110622, 20110624, 20110627])
    close = np.array([[4300.0], [4290.0], [4292.0], [440.0], [441.0]])
    prev = np.array([[4280.0], [4300.0], [4290.0], [4292.0], [440.0]])
    applied = r8.apply_splits(dates, close, prev, {"INE1": 0}, {"INE1": [(20110623, 10.0)], "INE2": [(1, 2.0)]})
    assert applied == (1, 0)
    assert prev[3, 0] == pytest.approx(429.2)
    prev2 = np.array([[4280.0], [4300.0], [4290.0], [4292.0], [4300.0]])
    close2 = np.array([[4300.0], [4290.0], [4292.0], [4301.0], [4310.0]])
    assert r8.apply_splits(dates, close2, prev2, {"INE1": 0}, {"INE1": [(20110623, 10.0)]}) == (0, 1)


def test_a_new_isin_after_a_split_continues_the_same_stock() -> None:
    day = "SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,\n"
    d1 = day + "AAA,EQ,1,1,1,1000,1,990,1,1,x,1,INE111A01011,\nBBB,EQ,1,1,1,50,1,50,1,1,x,1,INE222A01011,\n"
    d2 = day + "AAA,EQ,1,1,1,101,1,1000,1,1,x,1,INE111A01029,\nBBB,EQ,1,1,1,51,1,50,1,1,x,1,INE222A01011,\n"
    d3 = day + "CCC,EQ,1,1,1,9,1,9,1,1,x,1,INE333A01011,\n"  # BBB stops; CCC is a different symbol
    dates = np.array([20150101, 20150102, 20150105])
    days = [r8.parse_cm(d1), r8.parse_cm(d2), r8.parse_cm(d3)]
    p = r8.assemble(dates, days, [None] * 3, nifty_for(dates), {"INE111A01029": [(20150102, 10.0)]})
    assert p.isin == ["INE111A01011", "INE222A01011", "INE333A01011"]
    assert p.ret[1, 0] == pytest.approx(0.01)
    assert p.splits_applied == 1
    assert p.symbol[0] == "AAA"
