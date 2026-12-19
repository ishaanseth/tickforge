"""Round 85: timing the Nifty with its option smile."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r85  # noqa: E402
from r10 import b76_one  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT\n"
    "FUTIDX,NIFTY,28-Jan-2010,0,XX,1,1,1,5200,5200,9,9,9\n"
    "OPTIDX,NIFTY,28-Jan-2010,5200,CE,1,1,1,100,100,5,1,1\n"
    "OPTIDX,NIFTY,28-Jan-2010,5000,PE,1,1,1,30,30,0,1,1\n"
    "OPTIDX,BANKNIFTY,28-Jan-2010,9000,PE,1,1,1,30,30,5,1,1\n"
)


def test_parse_keeps_traded_nifty_options_and_futures() -> None:
    fut, opt = r85.parse85(OLD)
    assert fut == {20100128: 5200.0}
    assert opt.tolist() == [[20100128.0, 5200.0, 1.0, 100.0]]  # the untraded put is dropped
    assert r85.N_TESTS85 == 167


def test_readings_recover_a_flat_and_a_skewed_smile() -> None:
    f, t = 10000.0, 30 / 365
    rows = [[20300131, 10000, 1, b76_one(f, 10000, 0.20, t, True)],
            [20300131, 10000, 0, b76_one(f, 10000, 0.20, t, False)],
            [20300131, 9500, 0, b76_one(f, 9500, 0.26, t, False)],
            [20300228, 10000, 1, b76_one(f, 10000, 0.18, 58 / 365, True)],
            [20300228, 10000, 0, b76_one(f, 10000, 0.18, 58 / 365, False)]]  # fmt: skip
    rd = r85.readings([20300101], [({20300131: f, 20300228: f}, np.array(rows, dtype=float))])
    assert math.isclose(rd["skew"][0], 0.06, abs_tol=1e-3)
    assert math.isclose(rd["term"][0], 0.02, abs_tol=1e-3)
