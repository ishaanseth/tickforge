"""Round 57: index futures toward max pain before expiry."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r57  # noqa: E402
from r5common import side_costs  # noqa: E402


def test_max_pain_brute_force() -> None:
    strike = np.array([90.0, 100.0, 110.0, 90.0, 100.0, 110.0])
    is_call = np.array([1.0, 1.0, 1.0, 0.0, 0.0, 0.0])
    oi = np.array([5.0, 50.0, 100.0, 80.0, 30.0, 1.0])
    pays = {}
    for k in (90.0, 100.0, 110.0):
        pays[k] = sum(
            o * max(k - s, 0) if c else o * max(s - k, 0) for s, c, o in zip(strike, is_call, oi, strict=True)
        )
    assert r57.max_pain(strike, is_call, oi) == min(pays, key=lambda k: pays[k])


def test_parse_old_and_new_formats() -> None:
    old = (
        "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT\n"
        "FUTIDX,NIFTY,26-May-2016,0,XX,1,1,1,7800,7801,1,1,100\n"
        "OPTIDX,NIFTY,26-May-2016,7900,CE,1,1,1,20,20,1,1,300\n"
        "OPTSTK,NIFTYX,26-May-2016,7900,CE,1,1,1,20,20,1,1,300\n"
    )
    d = r57.parse57(old)
    assert d.fut["NIFTY"].tolist() == [[20160526.0, 7800.0, 7801.0]]
    assert d.opt["NIFTY"].tolist() == [[20160526.0, 7900.0, 1.0, 300.0]]
    new = (
        "TradDt,FinInstrmTp,TckrSymb,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,ClsPric,SttlmPric,OpnIntrst\n"
        "2026-12-16,IDO,BANKNIFTY,2026-12-30,2026-12-30,52000.00,PE,10,10,500\n"
    )
    assert r57.parse57(new).opt["BANKNIFTY"].tolist() == [[20261230.0, 52000.0, 0.0, 500.0]]


def test_trade_direction_and_threshold() -> None:
    t = r57.Trade("NIFTY", 20200130, 20200129, pain=10100.0, level=10000.0, ret=0.004)
    buy, sell = side_costs("nifty")
    assert r57.trade_return(t, 0.0) == pytest.approx(0.004 - buy - sell)
    assert r57.trade_return(t, 0.02) == 0.0
    down = r57.Trade("NIFTY", 20200130, 20200129, pain=9900.0, level=10000.0, ret=0.004)
    assert r57.trade_return(down, 0.0) == pytest.approx(-0.004 - buy - sell)
    assert r57.trade_return(r57.Trade("NIFTY", 1, 1, float("nan"), 1.0, 0.0), 0.0) is None


def test_bar() -> None:
    assert r57.N_TESTS57 == 121
    assert r57.ALPHA57 < 0.000414
