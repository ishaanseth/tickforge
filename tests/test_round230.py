"""Round 230: timing the Nifty with foreign investors' bond buying."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r230  # noqa: E402

DAY = (
    "<tr><td>04-Jan-2010</td><td>Equity</td><td>Stock Exchange</td><td>2688.80</td><td>1841.30</td><td>847.50</td>"
    "<td>181.55</td><td>Rs.46.68</td></tr><tr><td>Primary market &amp; others</td><td>13.70</td><td>27.10</td>"
    "<td>(13.40)</td><td>(2.88)</td></tr><tr><td>Sub-total</td><td>2702.50</td><td>1868.50</td><td>834.00</td>"
    "<td>178.67</td></tr><tr><td>Debt</td><td>Stock Exchange</td><td>1,065.10</td><td>214.10</td><td>851.00</td>"
    "<td>182.31</td></tr><tr><td>Primary market &amp; others</td><td>20.80</td><td>454.80</td><td>(434.00)</td>"
    "<td>(92.97)</td></tr><tr><td>Sub-total</td><td>1085.90</td><td>668.90</td><td>417.00</td><td>89.33</td></tr>"
)


def test_the_bar() -> None:
    assert r230.N_TESTS230 == 320
    assert abs(r230.ALPHA230 - 0.05 / 320) < 1e-12


def test_parse_debt_takes_the_debt_subtotal() -> None:
    assert r230.parse_debt(DAY.replace("&amp;", "&")) == {20100104: 417.0}
