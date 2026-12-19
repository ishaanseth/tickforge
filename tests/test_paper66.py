"""The paper record for round 66's 52-week-high rule."""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import paper66  # noqa: E402

FO = "FinInstrmTp,TckrSymb,XpryDt,ClsPric,SttlmPric,NewBrdLotQty\n"
CM = "TckrSymb,SctySrs,ClsPric,PrvsClsgPric,TtlTrfVal,ISIN\n"


def _zip(path: Path, text: str) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", text)
    path.write_bytes(buf.getvalue())


def _files(tmp: Path) -> None:
    (tmp / "fo").mkdir()
    (tmp / "cm").mkdir()
    _zip(tmp / "fo" / "20270104.zip", FO + "STF,AAA,2027-01-26,100,100,500\nIDF,NIFTY,2027-01-26,20000,20000,\n"
         "IDF,NIFTY,2027-02-23,20100,20100,\n")  # fmt: skip
    _zip(tmp / "fo" / "20270105.zip", FO + "STF,AAA,2027-01-26,50,50,1000\nIDF,NIFTY,2027-01-26,20200,20200,\n")
    _zip(tmp / "cm" / "20270104.zip", CM + "AAA,EQ,100,99,1,IN1\n")
    _zip(tmp / "cm" / "20270105.zip", CM + "AAA,EQ,51,100,1,IN1\n")


def test_a_bonus_issue_is_taken_out_by_the_lot_change(tmp_path: Path) -> None:
    _files(tmp_path)
    r = paper66.share_returns(np.array([20270104, 20270105]), tmp_path)
    assert r["AAA"][1] == pytest.approx(0.02)  # 51 on a halved price of 50, not a 49% fall


def test_market_follows_the_near_nifty_future(tmp_path: Path) -> None:
    _files(tmp_path)
    m = paper66.market(np.array([20270104, 20270105]), tmp_path)
    assert m[0] == 0.0
    assert m[1] == pytest.approx(0.01)
