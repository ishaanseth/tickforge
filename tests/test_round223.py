"""Round 223: the Nifty skew premium, three months at a time."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r7  # noqa: E402
import r223  # noqa: E402


def test_the_bar() -> None:
    assert r223.N_TESTS223 == 313
    assert abs(r223.ALPHA223 - 0.05 / 313) < 1e-12


def test_risk_reversal_on_the_target_expiry(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    put = r7.Opt(20200326, 9500.0, "PE", 120.0)
    call = r7.Opt(20200326, 10500.0, "CE", 80.0)
    near = r7.Opt(20200130, 9500.0, "PE", 40.0)

    class M:
        dates = (1, 2)
        close = (10000.0, 9000.0)

    c = r7.Ctx(M(), {1: [near, put, call]}, scale=0.0)  # type: ignore[arg-type]
    monkeypatch.setattr(r7, "leg_cost", lambda o, side, settle, scale=1.0: 0.0)
    v = r223.risk_reversal(c, r7.Period(0, 0, 202001), r7.Period(1, 1, 202003), 0.05)
    # March put sold at 120 ends 500 in the money; the call bought at 80 expires worthless
    assert v is not None
    assert math.isclose(v, (120.0 - 500.0 - 80.0) / 10000.0)
