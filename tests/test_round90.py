"""Round 90: the index futures' premium as a crowding sign."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r90  # noqa: E402


def test_a_rich_premium_is_sold() -> None:
    x = np.r_[np.zeros(250), [0.05, -0.05]]
    s = r90.signal(x)
    assert s[250] == -1.0
    assert s[251] == 1.0
    assert np.isnan(s[:250]).all()
    assert r90.N_TESTS90 == 174
