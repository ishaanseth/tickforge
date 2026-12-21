"""Round 219: the skew premium in Nifty options."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r7  # noqa: E402
import r219  # noqa: E402


def test_the_bar() -> None:
    assert r219.N_TESTS219 == 309
    assert abs(r219.ALPHA219 - 0.05 / 309) < 1e-12


def test_risk_reversal_sells_the_put_and_buys_the_call(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    put = r7.Opt(20200130, 9500.0, "PE", 50.0)
    call = r7.Opt(20200130, 10500.0, "CE", 30.0)
    monkeypatch.setattr(r7, "_setup", lambda c, p: ([put, call], 10000.0, 10600.0))
    monkeypatch.setattr(r7, "leg_cost", lambda o, side, settle, scale=1.0: 0.0)
    c = r7.Ctx(None, {})  # type: ignore[arg-type]
    v = r219.risk_reversal(c, None, 0.05)  # type: ignore[arg-type]
    # the put expires worthless (+50); the call pays 100 less its 30 premium (+70)
    assert v is not None
    assert math.isclose(v, 120.0 / 10000.0)
