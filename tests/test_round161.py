"""Round 161: drift after the biggest trading day."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r161  # noqa: E402


def test_the_bar() -> None:
    assert r161.N_TESTS161 == 251
    assert abs(r161.ALPHA161 - 0.05 / 251) < 1e-12


def test_event_score() -> None:
    n = r161.WINDOW + r161.BASE + 1
    r, v, m = np.zeros(n), np.ones(n), np.zeros(n)
    assert math.isnan(r161.event_score(r, v, m))  # no day trades three times its usual
    e = n - 10
    v[e] = 5.0
    r[e - 1 : e + 2] = [0.01, 0.05, 0.02]
    m[e] = 0.01
    assert math.isclose(r161.event_score(r, v, m), 0.07)
    v[n - 1] = 9.0  # the last day cannot be the event, as e + 1 is not yet known
    assert math.isclose(r161.event_score(r, v, m), 0.07)
