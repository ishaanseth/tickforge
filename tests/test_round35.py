"""Round 35: shares added to the Nifty 50."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common  # noqa: E402
import r8  # noqa: E402
import r35  # noqa: E402

NOTICE = """
                                  Replacements in Indices
The Index Maintenance Sub-Committee (IMSC) has decided to make the following
replacement of stocks in various indices as part of its periodic review. These changes
shall become effective from March
31, 2017 (close of March 30, 2017).

1)         NIFTY 50 Index

The following companies are being excluded:

     Sr.
                                Company Name                         Symbol
     No.
      1     Bharat Heavy Electricals Ltd.                        BHEL

The following companies are being included:

     Sr.
                                Company Name                         Symbol
     No.
      1     Indiabulls Housing Finance Ltd.                      IBULHSGFIN
      2     Indian Oil Corporation Ltd.                          IOC

* Replacement made on the basis of 6-month average free-float market capitalization.
  3     not a row of the table

2)         NIFTY Next 50 Index

The following companies are being included:

  Sr. No. Company Name                                Symbol
    1     Bharat Heavy Electricals Ltd.               BHEL
"""

OLD = """
(1)    S&P CNX Nifty Index

The following company will be included w.e.f. March 14, 2008:
  Sr. No.    Company Name
  1          Power Grid Corporation of India Ltd.
"""


def test_reading_a_notice() -> None:
    heads = [h for h, _ in r35.sections(NOTICE)]
    assert heads == ["NIFTY 50 Index", "NIFTY Next 50 Index"]
    assert all(r35.NIFTY50.match(h) for h in ("Nifty 50", "CNX Nifty Index:", "S&P CNX Nifty Index", "NIFTY 50"))
    assert not any(r35.NIFTY50.match(h) for h in ("NIFTY Next 50 Index", "CNX Nifty Junior Index", "Nifty 500"))
    assert r35.effective(NOTICE) == 20170331
    assert r35.effective(OLD) == 20080314
    lines = r35.sections(NOTICE)[0][1]
    assert r35.table(lines, r35.INCLUDED) == [
        ("Indiabulls Housing Finance Ltd.", "IBULHSGFIN"),
        ("Indian Oil Corporation Ltd.", "IOC"),
    ]
    assert r35.table(lines, r35.EXCLUDED) == [("Bharat Heavy Electricals Ltd.", "BHEL")]
    assert r35.table(r35.sections(OLD)[0][1], r35.INCLUDED) == [("Power Grid Corporation of India Ltd.", None)]


def test_additions_merge_a_repeated_notice_and_find_old_symbols() -> None:
    revised = OLD.replace("w.e.f. March 14, 2008", "w.e.f. March 10, 2008")
    adds = r35.additions([(20080226, "b.pdf", OLD), (20080301, "c.pdf", revised), (20170216, "a.pdf", NOTICE)])
    assert [(a.announced, a.effective, a.notice) for a in adds] == [
        (20080226, 20080310, "b.pdf"),
        (20170216, 20170331, "a.pdf"),
        (20170216, 20170331, "a.pdf"),
    ]
    later = NOTICE.replace("Bharat Heavy Electricals Ltd.", "Power Grid Corporation of India Limited").replace(
        "BHEL", "POWERGRID"
    )
    names = r35.name_symbols([later])
    assert r35.norm("Power Grid Corporation of India Ltd.") == r35.norm("Power Grid Corporation of India Limited")
    assert r35.with_symbols(adds, names)[0].symbol == "POWERGRID"


def toy(rets: np.ndarray, nifty: np.ndarray) -> r8.Panel:
    n, m = rets.shape
    d = np.datetime64("2010-01-01") + np.arange(n * 2)
    d = d[np.is_busday(d)][:n]
    dates = np.array([int(str(x).replace("-", "")) for x in d])
    close = 100.0 * np.cumprod(1.0 + np.nan_to_num(rets), axis=0)
    return r8.Panel(
        dates,
        [f"INE{j:03d}" for j in range(m)],
        close,
        rets.astype(np.float32),
        np.ones((n, m), np.float32),
        np.ones((n, m), bool),
        np.full((n, m), 0.5, np.float32),
        np.ones(n, bool),
        nifty,
        nifty,
        np.zeros(0, np.int64),
    )


def test_placing_and_the_book(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r35, "PRIOR_DAYS", 5)
    monkeypatch.setattr(r35, "MIN_PRIOR", 4)
    rets = np.zeros((30, 2))
    rets[12, 0], rets[13, 0], rets[12, 1] = 0.02, 0.01, 0.04
    nifty = np.zeros(30)
    nifty[12] = 0.01
    p = toy(rets, nifty)
    d = p.dates
    adds = [
        r35.Addition(int(d[9]), int(d[14]), "A Ltd.", "AAA", "x.pdf"),  # buy at close 10, exits at 13 or 12
        r35.Addition(int(d[2]), int(d[8]), "B Ltd.", "BBB", "x.pdf"),  # too little trading before
        r35.Addition(int(d[9]), int(d[11]), "C Ltd.", "CCC", "x.pdf"),  # early exit (close 9) before entry
        r35.Addition(int(d[9]), int(d[14]), "D Ltd.", None, "x.pdf"),
    ]
    cols = {(int(d[9]), "AAA"): 0, (int(d[2]), "BBB"): 1, (int(d[9]), "CCC"): 1}
    ev = r35.place(p, adds, cols)
    assert [e.why for e in ev] == ["", "too little trading before", "entry after exit", "no symbol"]
    assert (ev[0].entry, ev[0].exits) == (10, {"rebalance": 13, "early": 12})
    gross = replace_scale(p, 0.0)
    r = r35.book35(gross, ev, "rebalance")
    assert np.allclose(r[[11, 12, 13, 14]], [0.0, 0.01, 0.01, 0.0])
    assert np.allclose(r35.book35(gross, ev, "early")[[12, 13]], [0.01, 0.0])
    net = r35.book35(p, ev, "rebalance")
    buy, sell = r8.stock_costs()
    fbuy, fsell = r5common.side_costs("nifty")
    assert net[10] == pytest.approx(-(buy + fsell))
    assert net[13] == pytest.approx(0.01 - sell - fbuy)


def replace_scale(p: r8.Panel, s: float) -> r8.Panel:
    from dataclasses import replace

    return replace(p, cost_scale=s)


def test_bar() -> None:
    assert r35.N_TESTS35 == 99
    assert pytest.approx(0.05 / 99) == r35.ALPHA35
