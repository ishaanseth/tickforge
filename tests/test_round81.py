"""Round 81: option trading against share trading, and puts against calls."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r81  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT\n"
    "OPTSTK,INFY,29-Jun-2023,1100,CE,1,1,1,193,193,1,5.17,8400\n"
    "OPTSTK,INFY,29-Jun-2023,1000,PE,1,1,1,1,1,2,4.00,8400\n"
    "FUTSTK,INFY,29-Jun-2023,0,XX,1,1,1,1300,1300,9,99,1\n"
)
NEW = (
    "TradDt,FinInstrmTp,TckrSymb,StrkPric,OptnTp,TtlTrfVal\n"
    "2025-06-10,STO,INFY,1580.00,CE,7919742180.00\n"
    "2025-06-10,STF,INFY,,,1.0\n"
)


def test_parse_reads_option_notional_in_both_formats() -> None:
    assert r81.parse81(OLD) == {"INFY": (517000.0, 400000.0)}
    assert r81.parse81(NEW) == {"INFY": (7919742180.0, 0.0)}
    assert r81.N_TESTS81 == 161


def test_scores_buy_the_least_option_and_put_trading() -> None:
    days = np.array([20300101 + k for k in range(20)])
    ov = [{"A": (100.0, 50.0), "B": (100.0, 200.0)} for _ in days]
    c = r10.Ctx10(days, [{} for _ in days], {}, {}, np.zeros(20), expiries=[19])
    h = r10.Here(c, 19, 20300201)
    sv = {"A": np.full(20, 1000.0), "B": np.full(20, 10.0)}
    ideas = r81.make_ideas(ov, sv, days)
    a, b = (ideas["option_share"].score(h, s, {}) for s in ("A", "B"))
    assert a > b
    assert math.isclose(ideas["put_call"].score(h, "A", {}), -math.log(0.5))
    assert ideas["put_call"].score(h, "A", {}) > ideas["put_call"].score(h, "B", {})
