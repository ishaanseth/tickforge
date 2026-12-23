"""Round 269: the expiry-week unwind of in-the-money stock options before physical settlement."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r269  # noqa: E402

OLD_HEAD = "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,"
OLD = (
    OLD_HEAD
    + """OPEN_INT,CHG_IN_OI,TIMESTAMP,
FUTSTK,ABC,28-Nov-2019,0,XX,1,1,1,101,101.5,40,1,90000,0,21-NOV-2019,
FUTSTK,ABC,26-Dec-2019,0,XX,1,1,1,102,102,0,0,1000,0,21-NOV-2019,
OPTSTK,ABC,28-Nov-2019,90,CE,1,1,1,11,11,1,1,5000,0,21-NOV-2019,
OPTSTK,ABC,28-Nov-2019,110,CE,1,1,1,1,1,1,1,7000,0,21-NOV-2019,
OPTSTK,ABC,28-Nov-2019,110,PE,1,1,1,9,9,1,1,2000,0,21-NOV-2019,
OPTSTK,ABC,26-Dec-2019,90,CE,1,1,1,12,12,1,1,3000,0,21-NOV-2019,
OPTIDX,NIFTY,28-Nov-2019,12000,CE,1,1,1,1,1,1,1,9,0,21-NOV-2019,
"""
)

NEW_HEAD = (
    "TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,"
    "OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,"
    "ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4"
)
NEW = (
    NEW_HEAD
    + """
2026-12-16,2026-12-16,FO,NSE,STO,1,,XYZ,,2026-12-29,2026-12-28,1310.00,PE,X,1,1,1,67,67,1,1240,67,569500,0,753,1,1,F1,500,,,,,
2026-12-16,2026-12-16,FO,NSE,STF,2,,XYZ,,2026-12-29,2026-12-28,,,X,1,1,1,1245.7,1,1,1240,1245.7,1000,0,21066,1,1,F1,500,,,,,
"""
)


def test_the_bar() -> None:
    assert r269.N_TESTS269 == 373
    assert abs(r269.ALPHA269 - 0.05 / 373) < 1e-12
    assert r269.FIT269 == (201910, 202012)
    assert r269.TEST269 == (202101, 202611)


def test_parse_old_format_and_in_the_money_open_interest() -> None:
    fo = r269.parse269(OLD)
    assert set(fo.fut) == {"ABC"}
    assert set(fo.opt) == {"ABC"}
    near = r269.near_rows(fo.opt["ABC"], 20191128)
    assert len(near) == 3  # the December call is left out
    c, p = r269.itm_oi(near, 100.0)
    assert (c, p) == (5000.0, 2000.0)  # 90 call and 110 put are in the money; the 110 call is not
    price, traded = r269.fut_ref(fo.fut["ABC"], 20191128)
    assert price == 101.0
    assert traded


def test_parse_new_format_uses_actual_expiry() -> None:
    fo = r269.parse269(NEW)
    assert fo.opt["XYZ"][0, 0] == 20261228
    assert fo.opt["XYZ"][0, 3] == 569500
    assert r269.fut_ref(fo.fut["XYZ"], 20261228) == (1245.7, True)


def test_untraded_future_uses_settle() -> None:
    fut = np.array([[20191128.0, 0.0, 99.0, 0.0, 10.0]])
    assert r269.fut_ref(fut, 20191128) == (99.0, False)


def test_mean_quantity_needs_ten_days() -> None:
    q = np.full((30, 1), np.nan, dtype=np.float32)
    q[20:30, 0] = 100.0
    assert r269.mean_qty(q, 29, 0) == 100.0
    q[20, 0] = 0.0
    assert math.isnan(r269.mean_qty(q, 29, 0))


def test_pick_shorts_largest_and_buys_most_negative() -> None:
    sc = {f"S{i:02d}": float(i - 20) for i in range(40)}
    longs, shorts = r269.pick(sc, 10)  # type: ignore[misc]
    assert set(shorts) == {f"S{i:02d}" for i in range(30, 40)}
    assert set(longs) == {f"S{i:02d}" for i in range(10)}
    assert r269.pick(sc, 11) is None


def test_book_costs_one_round_trip_per_side() -> None:
    sc = {f"S{i:02d}": float(i) for i in range(40)}
    ret = {s: (0.01 if v < 10 else -0.02 if v >= 30 else 0.0) for s, v in sc.items()}
    m = r269.Month269(202001, 20200130, True, sc, 40, {}, {}, ret, {s: 0 for s in sc})
    out = r269.book(m, 10, 0.001)
    assert out is not None
    net, lg, sh = out
    assert abs(lg - 0.009) < 1e-12
    assert abs(sh - 0.019) < 1e-12
    assert abs(net - 0.028) < 1e-12


def test_skipped_month_is_zero() -> None:
    m = r269.Month269(202001, 20200130, False, {}, 0, {}, {}, {}, {})
    s = r269.run([m, m], 10, 202001, 202001)
    assert s["skipped"] == 2
    assert s["series"] == [[202001, 0.0], [202001, 0.0]]
