"""Round 181: following domestic institutions in index futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r181  # noqa: E402


def test_the_bar() -> None:
    assert r181.N_TESTS181 == 271
    assert abs(r181.ALPHA181 - 0.05 / 271) < 1e-12


def test_dii_net() -> None:
    assert math.isclose(r181.dii_net({"DII": (300.0, 100.0), "TOTAL": (1000.0, 1000.0)}), 0.2)
    assert math.isnan(r181.dii_net({"DII": (300.0, 100.0)}))
