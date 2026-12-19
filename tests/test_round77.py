"""Round 77: timing Nifty and Bank Nifty futures from F&O positioning."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r77  # noqa: E402
from r5common import side_costs  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,"
    "CHG_IN_OI,TIMESTAMP\n"
    "FUTIDX,NIFTY,28-Jan-2010,0,XX,1,1,1,5200,5201,1,1,1000,0,04-JAN-2010\n"
    "FUTIDX,NIFTY,25-Feb-2010,0,XX,1,1,1,5210,5211,1,1,300,0,04-JAN-2010\n"
    "OPTIDX,NIFTY,28-Jan-2010,5200,CE,1,1,1,50,50,1,1,400,0,04-JAN-2010\n"
    "OPTIDX,NIFTY,28-Jan-2010,5200,PE,1,1,1,40,40,1,1,600,0,04-JAN-2010\n"
    "FUTSTK,INFY,28-Jan-2010,0,XX,1,1,1,2600,2600,1,1,9,0,04-JAN-2010\n"
)


def _day(rows: list[list[float]], c: float = 1.0, p: float = 1.0) -> r77.Day77:
    return r77.Day77({"NIFTY": np.array(rows)}, {"NIFTY": (c, p)})


def test_parse_reads_index_futures_and_option_totals() -> None:
    d = r77.parse77(OLD)
    assert d.fut["NIFTY"].shape == (2, 4)
    assert d.fut["NIFTY"][0].tolist() == [20100128.0, 5200.0, 5201.0, 1000.0]
    assert d.opt["NIFTY"] == (400.0, 600.0)
    assert "INFY" not in d.fut
    assert r77.N_TESTS77 == 153


def test_leg_rolls_at_expiry_and_settles_there() -> None:
    days = [20300101, 20300102, 20300103]
    book = [
        _day([[20300102, 100, 100, 10], [20300201, 101, 101, 5]]),
        _day([[20300102, 99, 102, 10], [20300201, 103, 103, 5]]),
        _day([[20300201, 103 * 1.01, 103 * 1.01, 15]]),
    ]
    leg = r77.make_leg(days, book, "NIFTY")
    assert np.isclose(leg.ret[1], 0.02)  # settled at 102, not the close of 99
    assert leg.roll.tolist() == [False, True, False]
    assert np.isclose(leg.ret[2], 0.01)  # the next month's contract from the expiry close


def test_a_reading_sets_the_position_from_the_next_close() -> None:
    sig = np.array([1.0, -1.0, np.nan, 1.0])
    assert r77.positions(sig, 1).tolist() == [0.0, 1.0, -1.0, 0.0]
    assert r77.positions(np.array([1.0, -1.0, -1.0, -1.0, -1.0, -1.0, 1.0]), 5).tolist() == [0, 1, 1, 1, 1, 1, -1]


def test_buildup_reads_price_and_open_interest_together() -> None:
    leg = r77.Leg("NIFTY", np.arange(4), np.array([np.nan, 0.01, -0.01, 0.01]), np.zeros(4, dtype=bool),
                  np.ones(4), np.array([100.0, 110.0, 120.0, 100.0]), np.ones(4), [])  # fmt: skip
    s = r77.signal_buildup(leg, 0.0)
    assert np.isnan(s[0])
    assert s[1:].tolist() == [1.0, -1.0, 0.0]


def test_costs_are_paid_on_changes_and_rolls() -> None:
    leg = r77.Leg("NIFTY", np.arange(3), np.array([np.nan, 0.0, 0.0]), np.array([False, True, False]),
                  np.ones(3), np.ones(3), np.ones(3), [])  # fmt: skip
    buy, sell = side_costs("nifty")
    net = r77.daily_net(leg, np.array([1.0, 1.0, 1.0]))
    assert np.isclose(net[0], -buy)
    assert np.isclose(net[1], -(sell + buy))
    assert np.isclose(net[2], 0.0)
