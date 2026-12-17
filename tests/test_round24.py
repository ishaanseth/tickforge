"""Round 24: last month's winners on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r24  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def test_winners_is_last_months_return() -> None:
    rng = np.random.default_rng(2)
    p = toy(rng.normal(0, 0.01, (300, 5)))
    s = r8.signals(p)
    t = int(s.me[-2])
    prev = int(s.me[-3])
    want = s.index[t] / s.index[prev] - 1.0
    assert r24.winners(p, s, t, r24.RULE24) == pytest.approx(want)
    assert r24.winners(p, s, t, r24.RULE24) == pytest.approx(-r8.losers(p, s, t, {}))


def test_bar_and_rule() -> None:
    assert pytest.approx(0.05 / 88) == r24.ALPHA24
    assert r24.RULE24 == {"n": 40}
    assert r24.IDEAS24["winners"].grid == [{"n": 40}]
