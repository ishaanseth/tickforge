"""Round 270: delta-hedged stock straddles sorted by idiosyncratic volatility."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r270  # noqa: E402
from r7 import b76  # noqa: E402

OLD = """INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,X
OPTSTK,AAA,25-Jan-2017,100,CE,0,0,0,6.5,6.1,12,0,0,0
OPTSTK,AAA,25-Jan-2017,100,PE,0,0,0,9.9,4.2,0,0,0,0
OPTSTK,AAA,25-Jan-2017,110,CE,0,0,0,2.0,2.0,5,0,0,0
OPTSTK,AAA,23-Feb-2017,100,CE,0,0,0,8.0,8.0,5,0,0,0
OPTSTK,BBB,25-Jan-2017,50,CE,0,0,0,3.0,3.0,1,0,0,0
FUTSTK,AAA,25-Jan-2017,0,XX,0,0,0,101,101,10,0,0,0
"""

NEW = (
    "TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,"
    "FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,"
    "TtlTradgVol\n"
    "2025-01-06,2025-01-06,FO,NSE,STO,1,,AAA,,2025-01-30,2025-01-30,600.00,CE,N,0,0,0,34.00,0,0,0,42.90,0,0,13\n"
    "2025-01-06,2025-01-06,FO,NSE,STO,1,,AAA,,2025-01-30,2025-01-30,600.00,PE,N,0,0,0,0,0,0,0,21.5,0,0,0\n"
    "2025-01-06,2025-01-06,FO,NSE,STF,1,,AAA,,2025-01-30,2025-01-30,,,N,0,0,0,600,0,0,0,600,0,0,13\n"
)


def test_the_bar() -> None:
    assert r270.N_TESTS270 == 376
    assert abs(r270.ALPHA270 - 0.05 / 376) < 1e-12
    assert r270.FIT270 == (201607, 202012)
    assert r270.TEST270 == (202101, 202611)


def test_the_grid_and_limits() -> None:
    assert r270.GRID == (5, 3)
    assert r270.IVOL_DAYS == 60
    assert r270.MIN_UNIVERSE == 60
    assert r270.MIN_DAY_SHARE == 0.9
    assert r270.MAX_FLAT == 0.1


def test_groups_split_calm_and_wild() -> None:
    u = [(float(i), f"S{i:02d}") for i in range(61)]
    calm, wild = r270.groups(u, 5)
    assert calm == [f"S{i:02d}" for i in range(12)]
    assert wild == [f"S{i:02d}" for i in range(49, 61)]
    calm3, wild3 = r270.groups(u, 3)
    assert len(calm3) == len(wild3) == 20
    assert not set(calm3) & set(wild3)


def test_mark_prefers_a_traded_close() -> None:
    assert r270.mark(6.5, 6.1, 12) == 6.5
    assert r270.mark(9.9, 4.2, 0) == 4.2
    assert math.isnan(r270.mark(0.0, 0.0, 0))


def test_parse_old_format() -> None:
    got = r270.parse_legs(OLD, 20170125, {"AAA": 100.0})
    assert got == {"AAA": (6.5, 4.2)}


def test_parse_new_format() -> None:
    got = r270.parse_legs(NEW, 20250130, {"AAA": 600.0})
    assert got == {"AAA": (34.0, 21.5)}
    assert r270.parse_legs(NEW, 20250227, {"AAA": 600.0}) == {}


def test_option_costs_have_a_floor_of_half_a_rupee() -> None:
    cheap = r270.opt_cost(10.0, 500.0, True, 1.0)
    dear = r270.opt_cost(200.0, 500.0, True, 1.0)
    assert 0.5 < cheap < 0.6
    assert 2.0 < dear < 2.5
    assert r270.opt_cost(10.0, 500.0, True, 0.0) == 0.0
    assert abs(r270.opt_cost(10.0, 500.0, False, 2.0) - 2 * r270.opt_cost(10.0, 500.0, False, 1.0)) < 1e-12


def test_solve_recovers_the_volatility() -> None:
    v = b76(105.0, 100.0, 0.4, 20 / 365)[0]
    assert abs(r270.solve(v, 105.0, 100.0, 20 / 365) - 0.4) < 1e-4
    assert math.isnan(r270.solve(4.0, 105.0, 100.0, 20 / 365))  # below intrinsic value
    assert math.isnan(r270.solve(math.nan, 105.0, 100.0, 20 / 365))


def test_priced_pair_needs_both_legs_traded() -> None:
    opts = np.array([[100, 1, 5, 3, 0], [100, 0, 4, 0, 0], [110, 1, 2, 1, 0], [110, 0, 9, 2, 0], [90, 1, 12, 1, 0]],
                    dtype=float)  # fmt: skip
    assert r270.priced_pair(opts, 101.0) == 110.0
    assert r270.priced_pair(None, 101.0) is None
