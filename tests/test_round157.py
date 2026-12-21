"""Round 157: late-day price pressure."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r157  # noqa: E402


def test_the_bar() -> None:
    assert r157.N_TESTS157 == 247
    assert abs(r157.ALPHA157 - 0.05 / 247) < 1e-12


def test_last_gap() -> None:
    assert math.isclose(r157.last_gap(101.0, 100.0), math.log(1.01))
    assert math.isnan(r157.last_gap(0.0, 100.0))


def test_parse_both_formats() -> None:
    old = "SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE\nABC,EQ,1,2,1,100,102,99\nXYZ,BE,1,2,1,100,90,99\n"
    assert set(r157.parse_lc(old)) == {"ABC"}
    assert math.isclose(r157.parse_lc(old)["ABC"], math.log(1.02))
    new = "TckrSymb,SctySrs,LastPric,ClsPric\nABC,EQ,98,100\n"
    assert math.isclose(r157.parse_lc(new)["ABC"], math.log(0.98))
