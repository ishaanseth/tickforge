"""Round 126: stocks on the edge of the market's network."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r126  # noqa: E402


def test_the_bar() -> None:
    assert r126.N_TESTS126 == 216
    assert abs(r126.ALPHA126 - 0.05 / 216) < 1e-12


def test_strength_is_the_average_pairwise_correlation() -> None:
    rng = np.random.default_rng(0)
    m = rng.normal(size=300)
    a, b, d = m + 0.5 * rng.normal(size=300), m + 0.5 * rng.normal(size=300), rng.normal(size=300)
    a[:20] = np.nan
    s = r126.strength({"A": a, "B": b, "D": d})
    ab = float(np.corrcoef(a[20:], b[20:])[0, 1])
    ad = float(np.corrcoef(a[20:], d[20:])[0, 1])
    assert math.isclose(s["A"], (ab + ad) / 2, rel_tol=1e-9)
    assert s["D"] < s["A"]
    assert r126.strength({"A": a[:150], "B": b[:150], "D": d[:150]}) == {}  # fewer than 200 days each
