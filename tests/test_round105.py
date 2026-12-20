"""Round 105: selling index straddles overnight."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r105  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,"
    "CHG_IN_OI,TIMESTAMP,\n"
)


def _day(fut_open: float, fut_close: float, ce: tuple[float, float, float], pe: tuple[float, float, float]) -> str:
    return OLD + "".join([
        f"FUTIDX,NIFTY,31-Jan-2019,0,XX,{fut_open},0,0,{fut_close},0,10,0,0,0,X,\n",
        f"OPTIDX,NIFTY,17-Jan-2019,10800,CE,{ce[0]},0,0,{ce[1]},0,{ce[2]},0,0,0,X,\n",
        f"OPTIDX,NIFTY,17-Jan-2019,10800,PE,{pe[0]},0,0,{pe[1]},0,{pe[2]},0,0,0,X,\n",
        "OPTIDX,NIFTY,17-Jan-2019,10900,CE,1,0,0,30,0,5,0,0,0,X,\n",
    ])  # fmt: skip


def test_the_bar() -> None:
    assert r105.N_TESTS105 == 192
    assert abs(r105.ALPHA105 - 0.05 / 192) < 1e-12


def test_parse_reads_options_and_futures() -> None:
    b = r105.parse105(_day(10790, 10810, (60, 62, 9), (50, 52, 8)))
    opts, futs = b["NIFTY"]
    assert futs[20190131] == (10790.0, 10810.0)
    assert opts[(20190117, 10800.0, "CE")] == (60.0, 62.0, 9.0)


def test_a_flat_night_keeps_the_premium_less_costs() -> None:
    today = r105.parse105(_day(10800, 10800, (60, 62, 9), (50, 52, 8)))
    nxt = r105.parse105(_day(10800, 10805, (55, 60, 9), (45, 50, 8)))
    n = r105.night("NIFTY", 20190115, today, nxt)
    assert n is not None
    assert abs(n.gross - (114 - 100)) < 1.0  # the hedge on an at-the-money straddle is small
    assert n.pnl < n.gross


def test_no_trade_without_an_open_next_day() -> None:
    today = r105.parse105(_day(10800, 10800, (60, 62, 9), (50, 52, 8)))
    nxt = r105.parse105(_day(10800, 10805, (0, 60, 0), (45, 50, 8)))
    assert r105.night("NIFTY", 20190115, today, nxt) is None
