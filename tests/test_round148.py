"""Round 148: continuing overreaction."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r148  # noqa: E402


def test_the_bar() -> None:
    assert r148.N_TESTS148 == 238
    assert abs(r148.ALPHA148 - 0.05 / 238) < 1e-12


def test_score_weights_signs_by_volume_and_recency() -> None:
    assert math.isclose(r148.overreaction([0.01] * 12, [1.0] * 12), 1.0)
    assert math.isclose(r148.overreaction([-0.01] + [0.01] * 11, [1.0] * 12), (78 - 24) / 78)
    assert math.isnan(r148.overreaction([0.01] * 11, [1.0] * 11))
