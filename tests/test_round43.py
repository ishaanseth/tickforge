"""Round 43: futures traded value against the share's, on round 10's long-short book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r43  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

OLD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,CLOSE,CONTRACTS,VAL_INLAKH\n"
    "FUTSTK,A,25-Jul-2024,0,XX,10,5,2.5\nFUTSTK,A,29-Aug-2024,0,XX,10,1,0.5\n"
    "OPTSTK,A,25-Jul-2024,100,CE,1,9,9\nFUTIDX,NIFTY,25-Jul-2024,0,XX,1,9,9\nFUTSTK,B,25-Jul-2024,0,XX,1,0,0\n"
)
NEW = "FinInstrmTp,TckrSymb,XpryDt,TtlTrfVal\nSTF,A,2024-07-25,250000\nSTO,A,2024-07-25,9\nSTF,B,2024-07-25,40.5\n"


def test_parse_sums_stock_futures_in_rupees_in_both_formats() -> None:
    assert r43.parse43(OLD) == {"A": pytest.approx(300_000.0)}  # 3 lakh over two expiries; B traded nothing
    assert r43.parse43(NEW) == {"A": 250_000.0, "B": 40.5}


def test_score_is_minus_log_of_futures_over_share_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r43, "WINDOW", 2)
    monkeypatch.setattr(r43, "MIN_SHARE_DAYS", 2)
    c = ctx({"A": [100.0] * 7})
    fv = [{"A": 10.0}, {"A": 30.0}, {"A": 20.0}, {}, {}, {}, {}]
    nan = math.nan
    sv = {"A": np.array([1.0, 2.0, 3.0, nan, 5.0, 6.0, 7.0])}
    idea = r43.make_idea(fv, sv, c.days)
    assert idea.score(r10.Here(c, 1, 20200109), "A", {}) == pytest.approx(-math.log(40.0 / 3.0))
    assert idea.score(r10.Here(c, 2, 20200109), "A", {}) == pytest.approx(-math.log(50.0 / 5.0))
    assert math.isnan(idea.score(r10.Here(c, 0, 20200109), "A", {}))  # not WINDOW days behind it
    assert math.isnan(idea.score(r10.Here(c, 3, 20200109), "A", {}))  # one share value in the span
    assert math.isnan(idea.score(r10.Here(c, 5, 20200109), "A", {}))  # no futures traded
    assert math.isnan(idea.score(r10.Here(c, 2, 20200109), "B", {}))


def test_bar() -> None:
    assert r43.N_TESTS43 == 107
    assert r43.ALPHA43 == 0.05 / 107
