"""Round 115: expiry-day straddles on both indexes together, and round 114's settlement."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r105  # noqa: E402
import r114  # noqa: E402
import r115  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,"
    "CHG_IN_OI,TIMESTAMP,\n"
)


def _day(fut_open: float, fut_close: float) -> str:
    return OLD + "".join([
        f"FUTIDX,NIFTY,31-Jan-2019,0,XX,{fut_open},0,0,{fut_close},0,10,0,0,0,X,\n",
        "OPTIDX,NIFTY,17-Jan-2019,10800,CE,40,0,0,1,0,9,0,0,0,X,\n",
        "OPTIDX,NIFTY,17-Jan-2019,10800,PE,35,0,0,60,0,8,0,0,0,X,\n",
    ])  # fmt: skip


def test_the_bar() -> None:
    assert r115.N_TESTS115 == 202
    assert abs(r115.ALPHA115 - 0.05 / 202) < 1e-12


def test_settlement_uses_the_index_close_when_given() -> None:
    book = r105.parse105(_day(10810, 10760))
    t = r114.expiry_trade("NIFTY", 20190117, book, settle_at=10740.0)
    assert t is not None
    assert t.gross == 40 + 35 - 60  # the put settles 60 in the money against the index


def test_both_averages_the_two_indexes_by_month() -> None:
    a = [r114.Trade114(20190117, 10.0, 10.0, 10000.0)]
    b = [r114.Trade114(20190110, 30.0, 30.0, 10000.0), r114.Trade114(20190207, 5.0, 5.0, 10000.0)]
    months, r = r115.both([a, b], 201901, 201902)
    assert list(months) == [201901, 201902]
    assert abs(r[0] - 0.002) < 1e-12
    assert abs(r[1] - 0.0005) < 1e-12
