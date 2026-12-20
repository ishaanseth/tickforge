"""Round 114: selling index straddles at the open of expiry day."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r105  # noqa: E402
import r114  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,"
    "CHG_IN_OI,TIMESTAMP,\n"
)


def _day(fut_open: float, fut_close: float) -> str:
    return OLD + "".join([
        f"FUTIDX,NIFTY,17-Jan-2019,0,XX,{fut_open},0,0,{fut_close},0,10,0,0,0,X,\n",
        "OPTIDX,NIFTY,17-Jan-2019,10800,CE,40,0,0,1,0,9,0,0,0,X,\n",
        "OPTIDX,NIFTY,17-Jan-2019,10800,PE,35,0,0,60,0,8,0,0,0,X,\n",
        "OPTIDX,NIFTY,24-Jan-2019,10800,CE,90,0,0,80,0,8,0,0,0,X,\n",
    ])  # fmt: skip


def test_the_bar() -> None:
    assert r114.N_TESTS114 == 201
    assert abs(r114.ALPHA114 - 0.05 / 201) < 1e-12


def test_expiry_trade_keeps_premium_less_the_settlement_value() -> None:
    book = r105.parse105(_day(10810, 10760))
    assert r114.is_expiry("NIFTY", 20190117, book)
    assert not r114.is_expiry("NIFTY", 20190116, book)
    t = r114.expiry_trade("NIFTY", 20190117, book)
    assert t is not None
    assert t.gross == 40 + 35 - 40  # the put settles 40 in the money
    assert t.pnl < t.gross
