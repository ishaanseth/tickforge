"""Round 221: the Nifty calendar spread, each leg at its own at-the-money strike."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r7  # noqa: E402
import r221  # noqa: E402


def test_the_bar() -> None:
    assert r221.N_TESTS221 == 311
    assert abs(r221.ALPHA221 - 0.05 / 311) < 1e-12


def test_calendar_uses_the_back_months_own_strike(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    fc, fp = r7.Opt(20200130, 10000.0, "CE", 100.0), r7.Opt(20200130, 10000.0, "PE", 100.0)
    bc, bp = r7.Opt(20200227, 10050.0, "CE", 150.0), r7.Opt(20200227, 10050.0, "PE", 160.0)
    ac, ap = r7.Opt(20200227, 10050.0, "CE", 120.0), r7.Opt(20200227, 10050.0, "PE", 120.0)

    class M:
        dates = (1, 2)

    c = r7.Ctx(M(), {1: [fc, fp, bc, bp], 2: [ac, ap]}, scale=0.0)  # type: ignore[arg-type]
    p, nxt = r7.Period(0, 1, 202001), r7.Period(1, 1, 202002)
    monkeypatch.setattr(r7, "_setup", lambda c, p: ([fc, fp], 10020.0, 10000.0))
    v = r221.calendar(c, p, nxt, 1.0)
    # short front straddle keeps 200 (settled at the strike); the long back straddle loses 70
    assert v is not None
    assert math.isclose(v, (200.0 - 70.0) / 10020.0)
