"""Round 63: changes in call and put implied volatility."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r63  # noqa: E402


def _ctx(ivs_then: tuple[float, float], ivs_now: tuple[float, float]) -> r10.Ctx10:
    """Two expiry days (indices 0 and 2) with one stock, its future at 100 and ATM options priced by Black-76."""
    days = np.array([20270126, 20270127, 20270223])
    fut, opt = [], {}
    for i, (d, e) in enumerate(((20270126, 20270223), (20270127, 20270223), (20270223, 20270330))):
        fut.append({"AAA": np.array([[float(e), 100.0, 100.0, 5.0, 5.0]])})
        if i != 1:
            sig = ivs_then if i == 0 else ivs_now
            t = (np.datetime64(f"{e // 10000}-{e // 100 % 100:02d}-{e % 100:02d}")
                 - np.datetime64(f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d}")).astype(int) / 365.0  # fmt: skip
            rows = []
            for k in (95.0, 100.0, 105.0):
                for call, s in ((True, sig[0]), (False, sig[1])):
                    px = r10.b76_one(100.0, k, s, t, call)
                    rows.append([k, float(call), px, 10.0, 10.0])
            opt[i] = {"AAA": np.array(rows)}
    c = r10.Ctx10(days, fut, opt, {"AAA": np.zeros(3)}, np.zeros(3), expiries=[0, 2])
    return c


def test_changes_read_the_month_change_in_call_and_put_vol() -> None:
    c = _ctx((0.30, 0.32), (0.36, 0.31))
    d = r63.changes(r10.Here(c, 2, 20270330), "AAA")
    assert d is not None
    assert d[0] == pytest.approx(0.06, abs=1e-3)
    assert d[1] == pytest.approx(-0.01, abs=1e-3)
    q = {"score": "both", "n": 10}
    assert r63.iv_change(r10.Here(c, 2, 20270330), "AAA", q) == pytest.approx(0.07, abs=2e-3)


def test_no_change_on_the_first_expiry_day() -> None:
    c = _ctx((0.30, 0.32), (0.36, 0.31))
    assert r63.changes(r10.Here(c, 0, 20270223), "AAA") is None


def test_bar() -> None:
    assert r63.N_TESTS63 == 127
    assert abs(r63.ALPHA63 - 0.05 / 127) < 1e-12
