"""Round 45: shares added to the Nifty Next 50."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r35  # noqa: E402
import r45  # noqa: E402

NOTICE = """
These changes shall become effective from March
31, 2017 (close of March 30, 2017).

1)         NIFTY 50 Index

The following companies are being excluded:

     Sr.
                                Company Name                         Symbol
     No.
      1     Bharat Heavy Electricals Ltd.                        BHEL

The following companies are being included:

  Sr. No. Company Name                                Symbol
    1     Indian Oil Corporation Ltd.                 IOC

2)         NIFTY Next 50 Index

The following companies are being excluded:

  Sr. No. Company Name                                Symbol
    1     Indian Oil Corporation Ltd.                 IOC

The following companies are being included:

  Sr. No. Company Name                                Symbol
    1     Bharat Heavy Electricals Ltd.               BHEL
    2     Godrej Consumer Products Ltd.               GODREJCP
"""

OLD = """
(2)    CNX Nifty Junior Index:

The following company will be included w.e.f. March 14, 2008:
  Sr. No.    Company Name
  1          Power Grid Corporation of India Ltd.
"""


def test_headings() -> None:
    good = (
        "Nifty Next 50",
        "NIFTY Next 50 Index",
        "CNX Nifty Junior",
        "CNX Nifty Junior Index:",
        "S&P CNX Nifty Junior",
    )
    assert all(r45.NEXT50.match(h) for h in good)
    assert not any(r45.NEXT50.match(h) for h in ("NIFTY 50 Index", "Nifty 500", "Nifty Midcap 50", "Nifty 100"))


def test_additions_leave_out_nifty50_leavers_and_merge_repeats() -> None:
    revised = OLD.replace("March 14, 2008", "March 10, 2008")
    adds, leavers = r45.additions45(
        [(20080226, "b.pdf", OLD), (20080301, "c.pdf", revised), (20170216, "a.pdf", NOTICE)]
    )
    assert [(a.announced, a.effective, a.symbol) for a in adds] == [
        (20080226, 20080310, None),
        (20170216, 20170331, "GODREJCP"),
    ]
    assert [(a.announced, a.symbol) for a in leavers] == [(20170216, "BHEL")]


def test_check_counts_and_the_bar() -> None:
    assert abs(r45.ALPHA45 - 0.05 / 109) < 1e-12
    s = {"mean_month": 0.01, "years_up": 6, "years": 10, "p_one_sided": 0.0004}
    assert r45.passes45(s)
    assert not r45.passes45({**s, "p_one_sided": 0.0005})
    assert not r45.passes45({**s, "years_up": 5})
    assert r35.MAX_MISSING == 0.10
