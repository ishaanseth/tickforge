"""Round 271: BE-to-EQ moves and buying after IPO anchor unlocks."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r271  # noqa: E402

OLD = """SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,
ABC,EQ,10,11,9,10.5,10.5,10,100,1050,04-JAN-2010,5,INE000A01010,
XYZ,BE,5,5,4,4.4,4.4,4,10,44,04-JAN-2010,2,INE000B01010,
"""
NEW = (
    "TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,"
    "OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,"
    "ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4\n"
    "2026-12-16,2026-12-16,CM,NSE,STK,1,INE000C01010,PQR,BE,,,,,PQR LTD,1,1,1,22,22,20,,22,,,10,220,3,F1,1,,,,,\n"
)


def test_the_bar() -> None:
    assert r271.N_TESTS271 == 376
    assert abs(r271.ALPHA271 - 0.05 / 376) < 1e-12
    assert r271.FIT == {"be_eq": (201001, 202012), "anchor": (201307, 202012)}
    assert r271.TEST271 == (202101, 202611)
    assert r271.GRID == (10, 20)


def test_parse_both_formats() -> None:
    old = r271.parse271(OLD)
    assert [(r["sym"], r["series"], r["isin"], r["c"], r["p"]) for r in old] == [
        ("ABC", "EQ", "INE000A01010", 10.5, 10.0),
        ("XYZ", "BE", "INE000B01010", 4.4, 4.0),
    ]
    new = r271.parse271(NEW)
    assert (new[0]["sym"], new[0]["series"], new[0]["isin"], new[0]["c"], new[0]["p"], new[0]["v"]) == (
        "PQR", "BE", "INE000C01010", 22.0, 20.0, 220.0)  # fmt: skip


def test_be_to_eq_needs_twenty_be_lines_and_a_recent_one() -> None:
    b = r271.BeEvents()
    day = 20100101
    b.add(day, {"A", "B", "C"}, set())
    for k in range(20):  # A and B sit in BE for 20 files, C for 19
        day += 1
        b.add(day, set(), {"A", "B"} | ({"C"} if k > 0 else set()))
    day += 1
    b.add(day, {"A", "C"}, {"B"})  # A back to EQ (event), C back with only 19 BE lines (no event)
    assert b.out == [{"day": day, "sym": "A"}]
    for _ in range(6):  # B absent for 6 files: its last BE line is too old
        day += 1
        b.add(day, set(), set())
    day += 1
    b.add(day, {"B", "A"}, set())
    assert [e["sym"] for e in b.out] == ["A"]  # A was EQ the day before: no new event


def test_listings_skip_seen_isins_symbols_and_sme() -> None:
    lst = r271.Listings()
    row = {"p": 100.0, "v": 2e8}
    lst.add(20120105, [{"sym": "OLD", "series": "EQ", "isin": "", **row}])
    lst.add(20130102, [{"sym": "SEEN", "series": "EQ", "isin": "INE111A01010", **row}])
    lst.add(20130801, [
        {"sym": "NEWCO", "series": "BE", "isin": "INE222A01010", **row},
        {"sym": "OLD", "series": "EQ", "isin": "INE333A01010", **row},  # symbol seen in 2012
        {"sym": "SEEN", "series": "EQ", "isin": "INE111A01010", **row},
        {"sym": "SMECO", "series": "SM", "isin": "INE444A01010", **row},
        {"sym": "FUND", "series": "EQ", "isin": "INF555A01010", **row},
    ])  # fmt: skip
    lst.add(20130802, [{"sym": "SMECO", "series": "EQ", "isin": "INE444A01010", **row}])  # SME migration
    assert [e["sym"] for e in lst.out] == ["NEWCO"]


def test_unlock_days() -> None:
    days = np.arange(np.datetime64("2021-01-01"), np.datetime64("2023-01-01"))
    days = days[np.is_busday(days)]
    dates = np.array([int(str(d).replace("-", "")) for d in days])
    lists = [
        {"sym": "OLDIPO", "day": 20210111, "v": 2e8},  # Monday; allotment 2 business days earlier: Thu 7 Jan
        {"sym": "NEWIPO", "day": 20220413, "v": 2e8},  # allotment Mon 11 Apr 2022: 30 and 90 days
        {"sym": "SMALL", "day": 20210111, "v": 5e7},  # under Rs 10 crore
    ]
    ev = r271.unlock_events(dates, lists)
    assert [(e["sym"], e["span"], e["unlock"]) for e in ev] == [
        ("OLDIPO", 30, 20210208),  # 7 Jan + 30 = Sat 6 Feb -> Mon 8 Feb
        ("NEWIPO", 30, 20220511),  # 11 Apr + 30 = Wed 11 May
        ("NEWIPO", 90, 20220711),  # 11 Apr + 90 = Sun 10 Jul -> Mon 11 Jul
    ]
    di = {int(d): i for i, d in enumerate(dates)}
    assert ev[0]["buy"] == di[20210208] + 5


def test_book_equal_weight_costs_and_cash() -> None:
    table = {(1, "A"): 0.01, (2, "A"): 0.02, (2, "B"): 0.04, (3, "B"): -0.02}

    def rets(k: int, s: str) -> float:
        return table.get((k, s), 0.0)

    gross, held = r271.book([(0, "A"), (1, "B")], 2, rets, 6, gross=True)
    assert np.allclose(gross, [0.0, 0.01, 0.03, -0.02, 0.0, 0.0])
    assert held.tolist() == [False, True, True, True, False, False]
    net, _ = r271.book([(0, "A")], 2, rets, 6)
    cb, cs = r271.side_costs()
    assert np.isclose(net[1], 0.01 - cb)
    assert np.isclose(net[2], 0.02 - cs)
    assert np.isclose(cb + cs, 0.00015 + 0.002 + 2 * (0.0000297 + 0.000001 + 0.0001) * 1.18 + 0.002)
    skipped, _ = r271.book([(4, "A")], 2, rets, 6)  # runs past the data: left out
    assert not skipped.any()


def test_day_return_uses_eq_then_be_then_zero() -> None:
    dates = np.array([20200101, 20200102, 20200103])
    sret = np.array([[0.0], [0.05], [0.0]])
    has_eq = np.array([[True], [True], [False]])
    panel = (dates, {"A": 0}, sret, has_eq)
    be = {"20200103": {"A": -0.03, "Z": 0.9}}
    assert r271.day_return(1, "A", panel, be) == 0.05
    assert r271.day_return(2, "A", panel, be) == -0.03
    assert r271.day_return(2, "Z", panel, be) == 0.0  # beyond the 40% log move rule
    assert r271.day_return(0, "Q", panel, be) == 0.0
