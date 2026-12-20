"""Round 107: uncertainty about a share's volatility."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r107  # noqa: E402
from r7 import b76  # noqa: E402

HEAD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,"
    "CHG_IN_OI,TIMESTAMP,\n"
)


def test_the_bar() -> None:
    assert r107.N_TESTS107 == 194
    assert abs(r107.ALPHA107 - 0.05 / 194) < 1e-12


def test_parse_recovers_the_straddle_volatility_and_skips_near_expiries() -> None:
    t = (31 - 15) / 365.0
    px = b76(1000.0, 1000.0, 0.3, t)[0]
    text = HEAD + "".join([
        "FUTSTK,ABC,31-Jan-2019,0,XX,0,0,0,1000,0,10,0,0,0,X,\n",
        f"OPTSTK,ABC,31-Jan-2019,1000,CE,0,0,0,{px / 2},0,5,0,0,0,X,\n",
        f"OPTSTK,ABC,31-Jan-2019,1000,PE,0,0,0,{px / 2},0,5,0,0,0,X,\n",
    ])  # fmt: skip
    got = r107.parse107(text, 20190115)
    assert math.isclose(got["ABC"], 0.3, abs_tol=1e-4)
    assert r107.parse107(text, 20190128) == {}  # 3 days left: too near, and no later month listed


def test_vol_of_vol_needs_fifteen_values() -> None:
    flat = [0.3] * 20
    assert r107.vol_of_vol(flat) == 0.0
    assert math.isnan(r107.vol_of_vol([0.3] * 14 + [math.nan] * 6))
    wiggly = [0.3, 0.33] * 10
    assert math.isclose(r107.vol_of_vol(wiggly), 0.03 * (20 / 19) ** 0.5 / 0.315, rel_tol=1e-9)
