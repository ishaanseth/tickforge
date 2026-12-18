"""Round 53: rotating among the futures signals."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r53  # noqa: E402


def test_rotation_holds_signals_with_positive_past_sums() -> None:
    r = np.array(
        [
            [0.01, -0.02, 0.00],
            [0.01, 0.01, 0.00],
            [0.05, 0.03, 0.07],  # held: the first (0.02); the second sums to -0.01; the third to 0
            [-0.04, 0.02, 0.01],  # held: the first (0.06) and the second (0.04)
        ]
    )
    out, held = r53.rotate(r, 2)
    assert held.tolist() == [[True, False, False], [True, True, True]]
    assert out[0] == pytest.approx(0.05)
    assert out[1] == pytest.approx((-0.04 + 0.02 + 0.01) / 3)


def test_nothing_held_is_zero() -> None:
    r = np.array([[-0.01, -0.02], [0.03, 0.04]])
    out, held = r53.rotate(r, 1)
    assert out.tolist() == [0.0]
    assert not held.any()


def test_bar() -> None:
    assert r53.N_TESTS53 == 117
    assert pytest.approx(0.05 / 117) == r53.ALPHA53
    assert (r53.N53, r53.LOOKBACKS, r53.MIN_TRADED) == (20, (6, 12), 0.75)
    assert len(r53.SIGNALS) == 5
