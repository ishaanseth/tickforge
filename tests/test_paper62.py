"""The paper record for round 62's frozen book."""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import paper62  # noqa: E402
import r10  # noqa: E402


def test_weekdays_and_month_ends() -> None:
    assert paper62.weekdays(20270101, 20270105) == [20270101, 20270104, 20270105]
    assert paper62.month_end(202702) == 20270228
    assert paper62.month_end(202812) == 20281231
    assert paper62.month_done(20270129)  # a Friday, with a weekend to the month's end
    assert not paper62.month_done(20270128)
    assert paper62.weekdays_between(20270128, 20270129) == 0
    assert paper62.weekdays_between(20270129, 20270201) == 0
    assert paper62.weekdays_between(20270127, 20270129) == 1


def test_ledger_needs_every_part_and_counts_from_the_start() -> None:
    parts = {k: {202612: 0.5, 202701: 0.01, 202702: 0.02} for k in paper62.PARTS}
    parts["etf_switching"].pop(202702)  # the ETF month has not ended
    w = dict.fromkeys(paper62.PARTS, 0.25)
    rows = paper62.ledger(parts, w)
    assert [r["month"] for r in rows] == [202701]
    assert rows[0]["book"] == pytest.approx(0.01)
    assert rows[0]["growth"] == pytest.approx(1.01)


def test_ledger_files(tmp_path: Path) -> None:
    rows = paper62.ledger({k: {202701: 0.01, 202702: -0.005} for k in paper62.PARTS},
                          dict.fromkeys(paper62.PARTS, 0.25))  # fmt: skip
    s = paper62.write_ledger(rows, tmp_path, 20270226)
    paper62.write_readme(rows, s, tmp_path)
    assert s["months"] == 2
    assert s["months_up"] == 1
    assert s["total_return"] == pytest.approx(1.01 * 0.995 - 1)
    assert (tmp_path / "ledger.csv").read_text().splitlines()[0].startswith("month,dearest_options")
    assert "202702" in (tmp_path / "README.md").read_text()
    assert json.loads((tmp_path / "summary.json").read_text())["as_of"] == 20270226


def _zip(path: Path, text: str) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", text)
    path.write_bytes(buf.getvalue())


def test_share_returns_use_the_previous_close_and_round_8s_limit(tmp_path: Path) -> None:
    (tmp_path / "cm").mkdir()
    head = "TckrSymb,SctySrs,ClsPric,PrvsClsgPric,TtlTrfVal,ISIN\n"
    _zip(tmp_path / "cm" / "20270104.zip", head + "AAA,EQ,100,99,1,IN1\nBBB,EQ,50,49,1,IN2\n")
    _zip(tmp_path / "cm" / "20270105.zip", head + "AAA,EQ,110,100,1,IN1\nBBB,EQ,25,50,1,IN2\n")
    r = paper62.share_returns(np.array([20270104, 20270105]), tmp_path)
    assert np.isnan(r["AAA"][0])  # no span before the window's first day
    assert r["AAA"][1] == pytest.approx(0.10)
    assert r["BBB"][1] == 0.0  # a 50% fall is beyond round 8's limit


def test_truncate_keeps_only_what_was_known() -> None:
    days = np.array([20270104, 20270105, 20270106])
    fut = [{"A": np.array([[20270128.0, 100.0, 100.0, 1.0, 1.0]])} for _ in days]
    c = r10.Ctx10(days, fut, {0: {}, 2: {}}, {"A": np.array([np.nan, 0.01, 0.02])}, np.zeros(3))
    t = paper62.truncate(c, 1)
    assert t.days.tolist() == [20270104, 20270105]
    assert list(t.opt) == [0]
    assert t.cash["A"].tolist()[1] == 0.01
    assert paper62.next_expiry_of(t, 1) == 20270128


def test_the_record_starts_after_the_test() -> None:
    assert paper62.PAPER_START > 202611
    assert paper62.WINDOW_FROM < paper62.PAPER_START * 100


def test_ledger_adds_the_next_close_book_when_its_parts_are_there() -> None:
    parts = {k: {202701: 0.01} for k in paper62.SERIES}
    parts["away_next_close"] = {202701: -0.01}
    w = dict.fromkeys(paper62.PARTS, 0.25)
    row = paper62.ledger(parts, w)[0]
    assert row["book"] == pytest.approx(0.01)
    assert row["book_next_close"] == pytest.approx(0.005)
    assert row["growth_next_close"] == pytest.approx(1.005)
