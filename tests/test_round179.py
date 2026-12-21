"""Round 179: daytime reversal."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r179  # noqa: E402


def test_the_bar() -> None:
    assert r179.N_TESTS179 == 269
    assert abs(r179.ALPHA179 - 0.05 / 269) < 1e-12


def test_daytime_from_both_formats() -> None:
    old = "SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE\nABC,EQ,100,110,95,105,104,99\n"
    assert math.isclose(r179.parse_oc(old)["ABC"], math.log(1.05))
    new = "TckrSymb,SctySrs,OpnPric,ClsPric\nABC,EQ,100,98\n"
    assert math.isclose(r179.parse_oc(new)["ABC"], math.log(0.98))
    assert math.isnan(r179.daytime(0.0, 5.0))
