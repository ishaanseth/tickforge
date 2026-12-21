"""Round 208: timing the Nifty with implied correlation."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r208  # noqa: E402


def test_the_bar() -> None:
    assert r208.N_TESTS208 == 298
    assert abs(r208.ALPHA208 - 0.05 / 298) < 1e-12


def test_implied_corr_recovers_a_known_correlation() -> None:
    ivs = {"a": 0.3, "b": 0.3, "c": 0.9}
    size = {"a": 1.0, "b": 1.0, "c": 0.0}  # c has no futures, so it stays out
    rho = 0.5
    s_index = math.sqrt(0.25 * 0.09 * 2 + 2 * 0.25 * rho * 0.09)
    assert math.isclose(r208.implied_corr(s_index, ivs, size, basket=2), rho)
    assert math.isnan(r208.implied_corr(s_index, ivs, size, basket=3))


def test_oi_values_sums_futures_only() -> None:
    text = (
        "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,"
        "OPEN_INT,CHG_IN_OI,TIMESTAMP,\n"
        "FUTSTK,ABC,25-Jan-2017,0,XX,1,1,1,10,10,5,1,100,0,03-JAN-2017,\n"
        "FUTSTK,ABC,23-Feb-2017,0,XX,1,1,1,11,11,5,1,10,0,03-JAN-2017,\n"
        "OPTSTK,ABC,25-Jan-2017,10,CE,1,1,1,2,2,5,1,999,0,03-JAN-2017,\n"
    )
    assert r208.oi_values(text) == {"ABC": 1110.0}
