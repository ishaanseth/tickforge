"""Round 76: dear against cheap stock futures."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r76  # noqa: E402


def test_the_score_is_the_next_expiry_futures_price() -> None:
    fut = [{"AAA": np.array([[20300101.0, 1234.5, 1230.0, 5.0, 5.0], [20300201.0, 999.0, 999.0, 5.0, 5.0]])}]
    c = r10.Ctx10(np.array([20291231]), fut, {}, {"AAA": np.zeros(1)}, np.zeros(1), expiries=[0])
    assert r76.dear(r10.Here(c, 0, 20300101), "AAA", {}) == 1234.5
    assert r76.N_TESTS76 == 150
