"""Round 268: exclusion detection (persistence, no false events from gaps), schedule, weights and costs."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r251
import r268

FULL_A = [(20200130, 1.0, 1.0), (20200227, 1.0, 1.0), (20200326, 1.0, 1.0)]
FULL_B = [(20200227, 1.0, 1.0), (20200326, 1.0, 1.0), (20200430, 1.0, 1.0)]
DROP_B = [(20200227, 1.0, 1.0), (20200326, 1.0, 1.0)]


def market(
    n_files: int, dropped: dict[int, list[tuple[int, float, float]]]
) -> dict[int, dict[str, list[tuple[int, float, float]]]]:
    """Day 0 before the January expiry, then n_files days after it; symbol X's rows after it set per file."""
    days = [20200130] + [20200131 + i for i in range(n_files)]
    fu = {days[0]: {s: FULL_A for s in ("A", "B", "C", "X")}}
    for i, d in enumerate(days[1:]):
        fu[d] = {s: FULL_B for s in ("A", "B", "C")}
        fu[d]["X"] = dropped.get(i, FULL_B)
    return fu


def test_far_month_majority() -> None:
    day = {"A": {202002, 202003, 202004}, "B": {202002, 202003, 202004}, "C": {202002, 202003}}
    assert r268.far_month(day) == 202004
    assert r268.far_month({"A": {202002, 202003, 202004}, "B": {202002}, "C": {202002}}) == 202002


def test_detect_needs_three_files() -> None:
    fu = market(4, {0: DROP_B, 1: DROP_B, 2: DROP_B})
    ev = r268.detect(fu)
    assert [(e.sym, e.first, e.detect) for e in ev] == [("X", 20200131, 20200133)]
    assert ev[0].expiries == (20200227, 20200326)
    short = market(4, {0: DROP_B, 1: DROP_B})  # back to the full set on the third file
    assert r268.detect(short) == []


def test_missing_rows_do_not_make_events() -> None:
    fu = market(4, {})
    del fu[20200131]["X"]  # the symbol is missing from one file
    assert r268.detect(fu) == []
    fu = market(4, {})
    del fu[20200132]  # a whole file missing is simply not an available file
    assert r268.detect(fu) == []


def test_already_dropped_not_counted_again() -> None:
    fu = market(4, {0: DROP_B, 1: DROP_B, 2: DROP_B})
    fu[20200130]["X"] = FULL_A[:2]  # did not carry the old far month the day before
    assert r268.detect(fu) == []


def test_schedule_entry_after_detection_and_rolls() -> None:
    dates = np.array([20200203, 20200204, 20200205, 20200227, 20200228, 20200326, 20200327])
    ev = r268.Event(20200131, 20200203, "X", (20200227, 20200326))
    files = {20200203, 20200205, 20200227, 20200228, 20200326, 20200327}  # 20200204 file missing
    sched = r268.schedule(ev, dates, files)
    assert sched is not None
    t1, x, rolls = sched
    assert (t1, x, rolls) == (2, 5, [3])  # entry at the first day after D with a file


def test_book_weights_and_costs() -> None:
    dates = np.array([1, 2, 3, 4, 5])
    w = np.array([[0, 0], [1, 0], [0.5, 0.5], [0, 1], [0, 0]], dtype=float)
    r = np.full((5, 2), 0.01)
    b = r268.Book(dates, w, r, [[], [2]], np.full(5, 0.02), np.array([False, False, True, False, False]))
    s, cs, n, cn = r268.legs(b)
    half = r251.round_trip() / 2
    assert np.allclose(s, [0, -0.01, -0.01, -0.01, 0])
    # trades at each close: buy 1; trim 0.5 and add 0.5; close 0.5, add 0.5 and roll event 1's 0.5; close 1
    assert np.allclose(cs, [half, half, half + 2 * half * 0.5, half, 0])
    assert np.allclose(n, [0, 0.02, 0.02, 0.02, 0])
    assert np.allclose(cn, [half, 0, 2 * half, half, 0])  # Nifty rolls on day 2, live on 2 and 3
    assert np.allclose(r268.daily(b, hedged=False), s - cs)
    assert np.allclose(r268.daily(b, hedged=True, gross=True), s + n)


def test_parse_nifty_both_formats() -> None:
    old = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE\n"
           "FUTIDX,NIFTY,26-May-2016,0,XX,1,1,1,7840.1\nFUTIDX,BANKNIFTY,26-May-2016,0,XX,1,1,1,9\n"
           "OPTIDX,NIFTY,26-May-2016,7800,CE,1,1,1,50\n")  # fmt: skip
    assert r268.parse_nifty(old) == {20160526: 7840.1}
    new = ("FinInstrmTp,TckrSymb,XpryDt,ClsPric\nIDF,NIFTY,2025-09-30,24689.9\nIDO,NIFTY,2025-09-30,5\n"
           "IDF,NIFTYNXT50,2025-09-30,7\n")  # fmt: skip
    assert r268.parse_nifty(new) == {20250930: 24689.9}


def test_index_returns_bridges_gaps_and_rolls() -> None:
    dates = np.array([20200225, 20200226, 20200227, 20200228])
    nf = {20200225: {20200227: 100.0, 20200326: 101.0}, 20200227: {20200227: 110.0, 20200326: 111.0},
          20200228: {20200326: 122.1}}  # fmt: skip
    ret, roll = r268.index_returns(dates, nf)
    assert np.isnan(ret[0])
    assert np.isnan(ret[1])
    assert np.isclose(ret[2], 0.10)
    assert np.isclose(ret[3], 0.10)
    assert roll.tolist() == [False, False, True, False]
