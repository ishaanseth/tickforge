"""Round 131: the overnight tug of war."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r131  # noqa: E402


def test_the_bar() -> None:
    assert r131.N_TESTS131 == 221
    assert abs(r131.ALPHA131 - 0.05 / 221) < 1e-12


def test_a_negative_daytime_reversal_is_up_overnight_then_down() -> None:
    text = "SYMBOL,SERIES,OPEN,CLOSE,PREVCLOSE\nA,EQ,105,101,100\nB,EQ,95,99,100\nC,EQ,105,108,100\nD,BE,105,101,100\n"
    fl = r131.reversal_flags(r131.parse_oc(text))
    assert fl == {"A": True, "B": False, "C": False}


def test_abnormal_frequency_is_this_window_over_the_blocks_before() -> None:
    w = r131.WIN
    past = np.tile(np.r_[np.ones(5), np.zeros(w - 5)], r131.BLOCKS)  # 25% in every earlier block
    now = np.r_[np.ones(10), np.zeros(w - 10)]  # 50% now
    assert math.isclose(r131.abnormal_nr(np.r_[past, now]), 2.0)
    short = np.r_[past, now][-(r131.BLOCKS * w) :]
    assert math.isnan(r131.abnormal_nr(short))
