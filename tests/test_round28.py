"""Round 28: shares' overnight moves on round 10's long-short stock-futures book."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r28  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402

C = ctx({"A": [100.0] * 7})


def here(t: int) -> r10.Here:
    return r10.Here(C, t, 20200109)


OLD = """SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,
AAA,BE,99,1,1,1,1,100,1,1,04-JAN-2016,1,INE1,
AAA,EQ,110,1,1,1,1,100,1,1,04-JAN-2016,1,INE1,
BBB,EQ,0,1,1,1,1,100,1,1,04-JAN-2016,1,INE2,
CCC,N1,90,1,1,1,1,100,1,1,04-JAN-2016,1,INE3,
"""

NEW = """TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,OpnPric,ClsPric,PrvsClsgPric
2026-12-16,2026-12-16,CM,NSE,STK,1,INE1,AAA,EQ,95,1,100
"""


def test_overnight_from_both_file_formats() -> None:
    old = r28.parse_overnight(OLD)
    assert old == {"AAA": pytest.approx(math.log(1.1))}  # EQ preferred; no open for BBB; CCC's series not used
    assert r28.parse_overnight(NEW) == {"AAA": pytest.approx(math.log(0.95))}


def test_score_sums_the_window_and_needs_enough_days(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r28, "WINDOW", 3)
    monkeypatch.setattr(r28, "MIN_DAYS", 2)
    nan = math.nan
    on = {"A": np.array([9.0, 0.1, 0.2, nan, 0.3, 0.4, 9.0]), "B": np.array([0.1, nan, nan, nan, nan, 0.1, 0.1])}
    idea = r28.make_idea(on, C.days)
    assert idea.score(here(5), "A", {"side": "high"}) == pytest.approx(0.7)  # days 3 to 5, day 3 missing
    assert idea.score(here(5), "A", {"side": "low"}) == pytest.approx(-0.7)
    assert idea.score(here(2), "A", {"side": "high"}) == pytest.approx(9.3)  # days 0 to 2
    assert math.isnan(idea.score(here(1), "A", {"side": "high"}))  # not 3 days behind it
    assert math.isnan(idea.score(here(4), "B", {"side": "high"}))  # 0 of 3
    assert idea.score(here(6), "B", {"side": "high"}) == pytest.approx(0.2)  # days 4 to 6: 2 of 3


def test_bar() -> None:
    assert r28.N_TESTS28 == 92
    assert r28.ALPHA28 == 0.05 / 92
