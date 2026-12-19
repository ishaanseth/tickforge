"""Round 9's paper record: the Nifty weekly hedged straddle."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import paper9  # noqa: E402


def test_the_record_starts_in_2027_and_needs_round_5s_five_series() -> None:
    assert paper9.PAPER_START == 20270101
    assert set(paper9.TICKERS) == {"nifty", "bank", "sensex", "vix", "spx"}
