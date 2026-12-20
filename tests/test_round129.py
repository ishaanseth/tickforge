"""Round 129: buying after brokers' upgrades."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r129  # noqa: E402


def test_the_bar() -> None:
    assert r129.N_TESTS129 == 219
    assert abs(r129.ALPHA129 - 0.05 / 219) < 1e-12
    assert r129.WINDOWS == (30, 60)
