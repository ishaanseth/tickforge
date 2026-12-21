"""Round 169: the call-put information ratio."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r169  # noqa: E402
from r10 import b76_one  # noqa: E402


def test_the_bar() -> None:
    assert r169.N_TESTS169 == 259
    assert abs(r169.ALPHA169 - 0.05 / 259) < 1e-12


def test_cpir() -> None:
    f, t = 100.0, 30 / 365
    c105, p95 = b76_one(f, 105.0, 0.3, t, True), b76_one(f, 95.0, 0.3, t, False)
    opts = np.array([[105.0, 1.0, c105, 10.0, 1000.0], [95.0, 0.0, p95, 10.0, 1000.0]])
    x = r169.cpir(opts, f, t)
    assert 0.0 < x < 1.0
    more_calls = opts.copy()
    more_calls[0, 4] = 3000.0
    assert r169.cpir(more_calls, f, t) > x
    assert math.isnan(r169.cpir(opts[:1], f, t))
