"""Round 182: FIIs' stock futures positions as a market signal."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r182  # noqa: E402

SAMPLE = """Participant wise Open Interest (no. of contracts) in Equity Derivatives as on Jan 02, 2019
Client Type,Future Index Long,Future Index Short,Future Stock Long,Future Stock Short\t
Client,100,200,3000,1000
FII,50,60,700,300
TOTAL,150,260,3700,1300
"""


def test_the_bar() -> None:
    assert r182.N_TESTS182 == 272
    assert abs(r182.ALPHA182 - 0.05 / 272) < 1e-12


def test_parse_stock() -> None:
    rows = r182.parse_stock(SAMPLE)
    assert rows["FII"] == (700.0, 300.0)
    assert rows["CLIENT"] == (3000.0, 1000.0)
    assert r182.parse_stock("no table here") == {}
