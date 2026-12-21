"""Round 204: timing the Nifty with foreign investors' daily bond flows."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r204  # noqa: E402

OLD = (
    "<td>03-Jan-2012</td><td>Equity</td><td>Stock Exchange</td><td>447.00</td><td>507.60</td><td>(60.60)</td>"
    "<td>(11.37)</td> Debt Stock Exchange 1190.60 55.20 1135.30 213.02 Primary market & others 0.30 49.60 (49.30)"
    " (9.25) Sub-total 1190.90 104.80 1086.00 203.77 Total"
)
NEW = (
    "01-Oct-2025 Equity Stock Exchange 1.00 2.00 (1.00) (0.10) Debt-General Limit Stock Exchange 497.66 566.00 (68.34)"
    " (7.70) Primary market & others 195.92 234.72 (38.80) (4.37) Sub-total 693.58 800.72 (107.14) (12.07) Debt-VRR"
    " Stock Exchange 0.00 4.17 (4.17) (0.47) Primary market & others 285.00 22.59 262.41 29.55 Sub-total 285.00 26.76"
    " 258.24 29.08 Hybrid"
)


def test_the_bar() -> None:
    assert r204.N_TESTS204 == 294
    assert abs(r204.ALPHA204 - 0.05 / 294) < 1e-12


def test_parse_debt_both_formats() -> None:
    assert r204.parse_debt(OLD) == {20120103: 1086.0}
    out = r204.parse_debt(NEW)
    assert abs(out[20251001] - (-107.14 + 258.24)) < 1e-9
