"""Round 275: Sovereign Gold Bonds bought at a discount before RBI redemption, gold hedged with Gold BeES."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r275  # noqa: E402

OLD = """SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,
SGBAUG24,GB,4905,5009.5,4905,4985,4985,4927,126,621464.9,02-NOV-2020,17,IN0020160027,
GOLDBEES,EQ,47.98,47.98,44.37,44.62,44.57,44.32,2848516,126815447.83,02-NOV-2020,6834,INF204KB17I5,
ABC,EQ,10,11,9,10.5,10.5,10,100,1050,02-NOV-2020,5,INE000A01010,
"""
NEW = (
    "TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,"
    "OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,"
    "ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4\n"
    "2026-12-16,2026-12-16,CM,NSE,STK,1,IN0020200104,SGBJUN28,GB,,,,,2.5%GOLDBONDS2028SR-III,12498.00,12498.00,"
    "12400.00,12401.60,12400.00,12504.41,,12401.39,,,161,2003421.98,44,F1,1,,,,,\n"
)


def test_the_bar() -> None:
    assert r275.N_TESTS275 == 381
    assert abs(r275.ALPHA275 - 0.05 / 381) < 1e-12
    assert r275.FIT275 == (20201101, 20221231)
    assert r275.TEST275 == (20230101, 20261231)
    assert r275.THETAS == (0.02, 0.03, 0.04)
    assert r275.LEADS == (20, 40)


def test_names_and_dates() -> None:
    assert [r275.roman(s) for s in ("I", "IV", "IX", "XII", "XIV")] == [1, 4, 9, 12, 14]
    assert r275.scheme_key("2015", "I") == (2015, 1)
    assert r275.scheme_key("2016", "I") == (2015, 2)
    assert r275.scheme_key("2016", "II") == (2015, 3)
    assert r275.scheme_key("2017-18", "XIV") == (2017, 14)
    assert r275.add_months(date(2016, 8, 31), 6) == date(2017, 2, 28)
    assert r275.parse_date("Nov 06, 2020") == date(2020, 11, 6)


def test_bhav_rows_both_formats() -> None:
    old = r275.bhav_rows(OLD)
    assert [(r[0], r[1], r[2]) for r in old] == [("SGBAUG24", "GB", "IN0020160027"), ("GOLDBEES", "EQ", "INF204KB17I5")]
    assert old[0][3:] == (4985.0, 126.0, 621464.9)
    new = r275.bhav_rows(NEW)
    assert new == [("SGBJUN28", "GB", "IN0020200104", 12401.6, 161.0, 2003421.98)]


def test_window_days() -> None:
    dates = np.array([20221117, 20221118, 20221121, 20221122, 20221123, 20221124, 20221125, 20221128])
    # a week release dated Fri 25 Nov 2022: Monday 21 to Friday 25
    assert r275.window_days(dates, date(2022, 11, 25), True) == [2, 3, 4, 5, 6]
    # dated Tue 29 Nov: still the week ending Fri 25 Nov
    assert r275.window_days(dates, date(2022, 11, 29), True) == [2, 3, 4, 5, 6]
    # three business days ending on the release date
    assert r275.window_days(dates, date(2022, 11, 24), False) == [3, 4, 5]


def test_parse_release() -> None:
    text = (
        "Date : Nov 25, 2022 | In terms of GOI Notification (SGB 2015, Series I - Issue date November 30, 2015) on "
        "Sovereign Gold Bond Scheme ... of the week (Monday-Friday) preceding the date of redemption ... shall be "
        "₹5254/- (Rupees Five thousand two hundred and fifty four only) per unit of SGB"
    )
    r = r275.parse_release(1, date(2022, 11, 25), "Premature redemption ... Redemption Price for premature ...", text)
    assert (r["kind"], r["price"], r["week"]) == ("premature", 5254, True)
    assert r["issue_dates"] == ["2015-11-30"]
    assert r["named"] == {"2015-11-30": [2015, 1]}
    text3 = "Date : x | (SGB 2017-18 Series VI - Issue date November 06, 2017) three business days ₹5049/- per unit"
    r3 = r275.parse_release(2, date(2022, 11, 4), "Premature redemption ... Redemption Price", text3)
    assert not r3["week"]
    assert r3["named"] == {"2017-11-06": [2017, 6]}
    iss = "Date : x | The nominal value ... works out to ₹5,177/- per gram; issue price ₹5,127/- per gram"
    ri = r275.parse_release(3, date(2020, 11, 6), "Sovereign Gold Bond Scheme 2020-21 Series VIII-Issue Price", iss)
    assert (ri["kind"], ri["price"], ri["tranche"]) == ("issue", 5177, [2020, 8])
    # the six early releases with no issue date take it from the table
    early = r275.parse_release(51639, date(2021, 5, 27), "Early Redemption ... Redemption Price", "₹4837/- per unit")
    assert early["issue_dates"] == ["2015-11-30"]


def test_isin_map_runs_in_issue_order() -> None:
    bonds: dict[str, Any] = {
        k: {} for k in ("IN0020150119", "IN0020150085", "IN0020150101", "IN0020160027", "INF204KB17I5")
    }
    m = r275.isin_map(bonds)
    assert (m[(2015, 1)], m[(2015, 3)], m[(2016, 1)]) == ("IN0020150085", "IN0020150119", "IN0020160027")
    assert len(m) == 4


def toy() -> tuple[dict[str, Any], dict[str, Any], np.ndarray]:
    n = 12
    dates = np.arange(20210101, 20210101 + n)
    gold = {"c": np.full(n, 50.0), "q": np.full(n, 1000.0), "v": np.full(n, 50000.0)}
    bond = {"c": np.full(n, 4800.0), "q": np.full(n, 1000.0), "v": np.full(n, 4.8e6)}
    data = {"dates": dates, "bonds": {"IN0020150085": bond}, "gold": gold}
    k = np.full(n, 100.0)  # gold value 100 x 50 = 5000 a gram, so a 4% discount at 4800
    ev = {"isin": "IN0020150085", "due": "2021-01-12", "price": 5000.0, "coupon": 30.0, "i_r": 11, "i_last": 6,
          "window": [9, 10]}  # fmt: skip
    return ev, data, k


def test_entry_uses_the_day_before() -> None:
    ev, data, k = toy()
    disc = r275.discount(ev, data, k)
    assert abs(disc[0] - 0.04) < 1e-12
    disc[:] = 0.0
    disc[4] = 0.05  # read at the close of day 4: buy on day 5
    assert r275.entry_day(ev, data, disc, 0.04, 40) == 5
    assert r275.entry_day(ev, data, disc, 0.06, 40) is None
    disc[6] = 0.05  # day 7 is after the last entry day
    disc[4] = 0.0
    assert r275.entry_day(ev, data, disc, 0.04, 40) is None


def test_trade_without_gold_move() -> None:
    ev, data, k = toy()
    pnl, size, _ = r275.trade(ev, data, k, 3, 1.0, gross=True)
    # flat gold, bond bought at 4800 and redeemed at 5000 + 30 coupon
    assert size == min(r275.MAX_SIZE, 0.1 * 4.8e6)
    assert abs(pnl.sum() / size - 230.0 / 4800.0) < 1e-12
    assert len(pnl) == 9
    net, _, _ = r275.trade(ev, data, k, 3, 1.0, gross=False)
    assert net.sum() < pnl.sum()


def test_hedge_cancels_gold() -> None:
    ev, data, k = toy()
    data["gold"]["c"][5:] = 55.0  # gold up 10% after entry
    data["gold"]["v"][5:] = 55000.0
    ev["price"] = 5500.0  # RBI's price moves with gold
    pnl, size, _ = r275.trade(ev, data, k, 3, 1.0, gross=True)
    q = size / 4800.0
    expect = q * (5500.0 + 30.0 - 4800.0) - q * 100.0 * (55.0 - 50.0)
    assert abs(pnl.sum() - expect) < 1e-6
    assert abs(pnl.sum() / size - 230.0 / 4800.0) < 1e-12


def test_gold_factor_uses_earlier_releases_only() -> None:
    dates = np.array([20210104, 20210105, 20210106, 20210107, 20210108, 20210111, 20210112])
    gold = {"c": np.array([50.0, 50.0, 50.0, 60.0, 60.0, 60.0, 60.0])}
    rel = [{"kind": "issue", "price": 5000, "date": d, "week": False} for d in ("2021-01-06", "2021-01-07")]
    rel.append({"kind": "premature", "price": 6000, "date": "2021-01-08", "week": False})
    r275.K_RELEASES, keep = 1, r275.K_RELEASES
    try:
        k = r275.gold_factor({"releases": rel}, {"dates": dates, "gold": gold})
    finally:
        r275.K_RELEASES = keep
    assert np.isnan(k[2])  # 6 Jan: no release dated before it
    assert abs(k[3] - 100.0) < 1e-12  # 7 Jan: the 6 Jan release only
    assert abs(k[5] - 6000.0 / (170.0 / 3.0)) < 1e-9  # 11 Jan: the 8 Jan release


def test_deadline_from_calendar() -> None:
    dates = np.array([20240401 + i for i in range(30)])  # toy day numbers, increasing
    due = date(2024, 4, 23)
    assert r275.deadline(due, None, dates) == date(2024, 4, 13)
    # a calendar published in time with a 11-day gap is used
    assert r275.deadline(due, ("2024-04-12", "2024-03-01"), dates) == date(2024, 4, 12)
    # a calendar row giving the coupon date itself (a misprint) falls back to ten days
    assert r275.deadline(due, ("2024-04-23", "2024-03-01"), dates) == date(2024, 4, 13)
    # a calendar published after the fallback last entry day is not known in time
    assert r275.deadline(due, ("2024-04-12", "2024-04-20"), dates) == date(2024, 4, 13)


def test_stated_days() -> None:
    assert r275.stated_days("week November 21-25, 2022") == [20221121, 20221122, 20221123, 20221124, 20221125]
    assert r275.stated_days("period May 31 to June 02, 2023") == [20230531, 20230601, 20230602]
    assert r275.stated_days("three business days i.e., December 31, 2025, January 01, 2026, and January 02, 2026") == [
        20251231,
        20260101,
        20260102,
    ]
    assert r275.stated_days("three business days i.e., November 02, 03 and 04, 2022") == [20221102, 20221103, 20221104]
