"""Round 274: lending files are read right, windows end at the signal day and the score has the plan's signs."""

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r10
import r54
import r274

ROW = (
    "ASHOK LEYLAND LTD             ,ASHOKLEY  ,X9,03-SEP-2020,N,0000000.49,0000000.10,0000000.10,0000000.10,0000000.10,"
    "    ,          1000,            100.00,0000000.49,0000000.10,03-AUG-2020,       1"
)


def test_parse() -> None:
    assert r274.parse_slb(ROW + "\n\nTotal,1,2\n") == [("ASHOKLEY", 20200903, 1000.0, 100.0)]
    assert r274.parse_slb(ROW.replace("          1000", "             0")) == []


def test_score_signs() -> None:
    before = {s: (100.0, 0.02) for s in "ABCDEFG"}
    now = {"A": (300.0, 0.06), "B": (200.0, 0.03), "C": (50.0, 0.01), "D": (20.0, 0.005), "E": (200.0, 0.01),
           "F": (100.0, 0.05), "H": (10.0, 0.1)}  # fmt: skip
    t = r274.score_table(now, before)
    assert t == {"A": -1.0, "B": -0.5, "C": 0.5, "D": 1.0}  # E and F are mixed or flat, G and H lack a window


def context(monkeypatch: pytest.MonkeyPatch, loans: dict[int, list[r274.Loan]]) -> Any:
    days = np.array([20200101 + i for i in range(28)])
    fut = [{s: np.array([[20200228.0, 100.0, 100.0, 5.0, 10.0]]) for s in "AB"} for _ in days]
    monkeypatch.setattr(r274, "read_slb", lambda d: loans.get(d))
    monkeypatch.setattr(r54, "read_dividends", lambda: {"B": [20200112]})
    return r10.Ctx10(days, fut, {}, {}, np.zeros(28), expiries=[5, 12, 20])


def test_windows_and_dividends(monkeypatch: pytest.MonkeyPatch) -> None:
    def day(q: float, fee: float) -> list[r274.Loan]:
        return [(s, 20200131, q, q * fee) for s in "AB"]

    loans = {20200101 + i: day(10.0, 1.0) for i in range(28)}
    for i in range(13, 28):
        loans[20200101 + i] = day(30.0, 2.0)
    c = context(monkeypatch, loans)
    sig = r274.Signal(c)
    assert sig.lent == {20: 2}
    assert set(sig.table[20]) == {"A"}  # B went ex-dividend inside the windows
    assert sig.table[20]["A"] < 0
    now = r274.window_sums(r274.lending(c), 12, 20)
    assert now["A"][0] == pytest.approx(30.0)
    # after the signal day nothing matters
    for i in range(21, 28):
        loans[20200101 + i] = day(1.0, 9.0)
    assert r274.Signal(context(monkeypatch, loans)).table == sig.table
    # a side with fewer than n stocks gives no scores
    h = r10.Here(c, 20, 20200228)
    assert np.isnan(sig.score(h, "A", {"n": 1}))


def test_fee_is_a_yearly_share_of_the_price(monkeypatch: pytest.MonkeyPatch) -> None:
    c = context(monkeypatch, {20200101: [("A", 20200131, 10.0, 5.0)]})  # Rs 0.5 on Rs 100 for 30 days
    got = r274.window_sums(r274.lending(c), -1, 3)
    assert got["A"][1] == pytest.approx(0.005 * 365 / 30)
