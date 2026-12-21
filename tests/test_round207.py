"""Round 207: timing the Nifty with the rupee's last month."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r207  # noqa: E402

PAGE = (
    "02-Jan-2019 Equity Stock Exchange 2193.74 1721.67 472.07 67.72 Rs.69.7131 Primary market & others 0.00 0.45"
    " 03-Jan-2019 Equity Stock Exchange 2785.19 3186.34 (401.15) (57.63) Rs.69.6089 Primary"
)


def test_the_bar() -> None:
    assert r207.N_TESTS207 == 297
    assert abs(r207.ALPHA207 - 0.05 / 297) < 1e-12


def test_parse_rates() -> None:
    assert r207.parse_rates(PAGE) == {20190102: 69.7131, 20190103: 69.6089}
