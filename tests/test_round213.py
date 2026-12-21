"""Round 213: India against emerging markets, turned round."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r212  # noqa: E402
import r213  # noqa: E402


def test_the_bar() -> None:
    assert r213.N_TESTS213 == 303
    assert abs(r213.ALPHA213 - 0.05 / 303) < 1e-12


def test_readings_turn_round_212s(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(r212, "readings212", lambda: [(1, 1.0), (2, -1.0), (3, math.nan)])
    out = r213.readings213()
    assert out[:2] == [(1, -1.0), (2, 1.0)]
    assert math.isnan(out[2][1])
