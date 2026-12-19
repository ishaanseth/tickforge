"""Round 80: following clients' index futures positioning."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r79  # noqa: E402
import r80  # noqa: E402


def test_following_clients_is_long_when_their_share_rises() -> None:
    x = np.array([0.5] * 20 + [0.6, 0.4])
    s, hold = r79.signal("fii_level", {"lookback": 20, "hold": 1}, r80.follow({"FII": -x, "CLIENT": x}))
    assert hold == 1
    assert s[20] == 1.0
    assert s[21] == -1.0
    assert r80.N_TESTS80 == 159
