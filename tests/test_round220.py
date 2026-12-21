"""Round 220: selling the front of the Nifty volatility curve."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r220  # noqa: E402


def test_the_bar() -> None:
    assert r220.N_TESTS220 == 310
    assert abs(r220.ALPHA220 - 0.05 / 310) < 1e-12


def test_fees_scale_and_floor() -> None:
    assert r220.fees(100.0, 0.0) == 0.0
    assert math.isclose(r220.fees(10.0, 2.0), 2 * r220.fees(10.0, 1.0))
    assert r220.fees(10.0, 1.0) > 0.5  # slippage of at least Rs 0.50 a leg
