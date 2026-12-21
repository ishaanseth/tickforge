"""Round 206: timing the Nifty with the number of new listings."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r206  # noqa: E402

OLD = "SYMBOL,SERIES,OPEN,ISIN\nABC,EQ,1,INE001A01036\nXYZ,BE,1,INE002A01018\n"
NEW = "TradDt,ISIN,TckrSymb,SctySrs\n2025-01-02,INE003A01024,DEF,EQ\n2025-01-02,INF004A01018,ETF1,EQ\n"


def test_the_bar() -> None:
    assert r206.N_TESTS206 == 296
    assert abs(r206.ALPHA206 - 0.05 / 296) < 1e-12
    assert r206.MAX_PER_DAY == 10


def test_eq_pairs_both_formats() -> None:
    assert r206.eq_pairs(OLD) == [("ABC", "INE001A01036")]
    assert r206.eq_pairs(NEW) == [("DEF", "INE003A01024"), ("ETF1", "INF004A01018")]
    assert r206.eq_pairs("SYMBOL,SERIES,OPEN\nABC,EQ,1\n") == []
