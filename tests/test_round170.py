"""Round 170: four weak fit-year signals combined."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r170  # noqa: E402


def test_the_bar() -> None:
    assert r170.N_TESTS170 == 260
    assert abs(r170.ALPHA170 - 0.05 / 260) < 1e-12


def test_centred_ranks_share_ties() -> None:
    r = r170.centred_ranks({"a": 1.0, "b": 2.0, "c": 2.0, "d": 3.0, "e": math.nan})
    assert r == {"a": -0.5, "b": 0.0, "c": 0.0, "d": 0.5}


def test_combine_needs_three() -> None:
    p = {"a": 1.0, "b": 2.0, "c": 3.0}
    q = {"a": 3.0, "b": 2.0}
    out = r170.combine([p, p, p, q])
    assert set(out) == {"a", "b", "c"}
    assert math.isclose(out["a"], (-0.5 * 3 + 0.5) / 4)
    assert set(r170.combine([p, q, q, q])) == {"a", "b"}
