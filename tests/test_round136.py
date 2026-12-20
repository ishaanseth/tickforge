"""Round 136: call against put open-interest growth in stock options."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r136  # noqa: E402


def test_the_bar() -> None:
    assert r136.N_TESTS136 == 226
    assert abs(r136.ALPHA136 - 0.05 / 226) < 1e-12


def test_open_interest_is_summed_by_expiry_and_side_in_both_formats() -> None:
    old = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN_INT\n"
           "OPTSTK,ABC,28-Jun-2018,100,CE,10\nOPTSTK,ABC,28-Jun-2018,110,CE,5\nOPTSTK,ABC,28-Jun-2018,100,PE,7\n"
           "FUTSTK,ABC,28-Jun-2018,0,XX,99\n")  # fmt: skip
    assert r136.parse_oi(old) == {"ABC": {(20180628, True): 15.0, (20180628, False): 7.0}}
    new = ("FinInstrmTp,TckrSymb,XpryDt,FininstrmActlXpryDt,OptnTp,OpnIntrst\n"
           "STO,ABC,2026-12-29,2026-12-29,CE,4\nSTF,ABC,2026-12-29,2026-12-29,,9\n")  # fmt: skip
    assert r136.parse_oi(new) == {"ABC": {(20261229, True): 4.0}}


def test_growth_counts_only_later_expiries() -> None:
    before = {(20200130, True): 100.0, (20200227, True): 10.0, (20200227, False): 10.0}
    now = {(20200130, True): 1.0, (20200227, True): 40.0, (20200227, False): 20.0}
    assert math.isclose(r136.oi_growth(now, before, 20200130), math.log(4) - math.log(2))
    assert math.isnan(r136.oi_growth({(20200227, True): 5.0}, before, 20200130))
