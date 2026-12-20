"""Round 119: short index strangles in the last three days."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r105  # noqa: E402
import r119  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,"
    "CHG_IN_OI,TIMESTAMP,\n"
)
ROWS = [
    "FUTIDX,NIFTY,31-Jan-2019,0,XX,0,0,0,10000,0,10,0,0,0,X,\n",
    "OPTIDX,NIFTY,17-Jan-2019,10200,CE,0,0,0,12,0,9,0,0,0,X,\n",
    "OPTIDX,NIFTY,17-Jan-2019,10300,CE,0,0,0,5,0,9,0,0,0,X,\n",
    "OPTIDX,NIFTY,17-Jan-2019,9800,PE,0,0,0,15,0,9,0,0,0,X,\n",
    "OPTIDX,NIFTY,17-Jan-2019,9700,PE,0,0,0,6,0,0,0,0,0,X,\n",
]


def test_the_bar() -> None:
    assert r119.N_TESTS119 == 206
    assert abs(r119.ALPHA119 - 0.05 / 206) < 1e-12


def test_strangle_picks_strikes_near_the_width_and_settles_on_the_index() -> None:
    book = r105.parse105(OLD + "".join(ROWS))
    t = r119.strangle_trade("NIFTY", 20190117, book, 9750.0, 0.02)
    assert t is not None
    assert t.gross == 12 + 15 - 50  # the 9800 put settles 50 in the money
    t3 = r119.strangle_trade("NIFTY", 20190117, book, 10000.0, 0.03)
    assert t3 is not None
    assert t3.gross == 5 + 15  # 10300 call; the 9700 put did not trade, so 9800 is used
