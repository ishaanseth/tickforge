"""Round 59: stock futures and max pain before the monthly expiry."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r59  # noqa: E402


def test_parse_keeps_only_the_coming_expiry_in_both_formats() -> None:
    old = (
        "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT\n"
        "OPTSTK,INFY,26-May-2016,1200,CE,1,1,1,20,20,1,1,300\n"
        "OPTSTK,INFY,26-May-2016,1100,PE,1,1,1,20,20,1,1,50\n"
        "OPTSTK,INFY,30-Jun-2016,1200,CE,1,1,1,20,20,1,1,999\n"
        "OPTIDX,NIFTY,26-May-2016,7900,CE,1,1,1,20,20,1,1,300\n"
    )
    d = r59.parse59(old, 20160526)
    assert list(d) == ["INFY"]
    assert d["INFY"].tolist() == [[1200.0, 1.0, 300.0], [1100.0, 0.0, 50.0]]
    new = (
        "TradDt,FinInstrmTp,TckrSymb,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,ClsPric,SttlmPric,OpnIntrst\n"
        "2024-07-24,STO,TCS,2024-07-25,2024-07-25,4000,PE,1,1,70\n"
        "2024-07-24,STF,TCS,2024-07-25,2024-07-25,,,4100,4100,10\n"
    )
    d = r59.parse59(new, 20240725)
    assert d["TCS"].tolist() == [[4000.0, 0.0, 70.0]]


def test_pain_gap_needs_strikes_on_both_sides() -> None:
    ks = np.arange(90.0, 111.0, 2.0)  # 90..110, 11 strikes
    calls = np.column_stack([ks, np.ones_like(ks), np.full_like(ks, 10.0)])
    puts = np.column_stack([ks, np.zeros_like(ks), np.full_like(ks, 10.0)])
    rows = np.vstack([calls, puts])
    assert r59.pain_gap(rows, 100.0) == pytest.approx(0.0)
    assert math.isnan(r59.pain_gap(rows, 95.0))  # only 2 live strikes below 95


def test_book_direction_and_costs() -> None:
    syms = [f"S{i:02d}" for i in range(8)]
    gap = {s: float(i) for i, s in enumerate(syms)}  # S07 furthest above
    ret = {s: 0.01 * i for i, s in enumerate(syms)}
    m = r59.Month59(202101, gap, ret, 0)
    toward = r59.book59(m, 1, 2, 0.001)
    assert toward is not None
    assert toward[1] == pytest.approx((0.07 + 0.06) / 2 - 0.001)
    assert toward[2] == pytest.approx(-(0.00 + 0.01) / 2 - 0.001)
    away = r59.book59(m, -1, 2, 0.001)
    assert away is not None
    assert away[0] == pytest.approx(-toward[0] - 0.004)
    assert r59.book59(m, 1, 3, 0.0) is None  # fewer than 4n shares


def test_bar() -> None:
    assert r59.N_TESTS59 == 123
    assert abs(r59.ALPHA59 - 0.05 / 123) < 1e-12
