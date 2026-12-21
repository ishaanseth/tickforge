"""Round 187: buying shares after a close locked at their lower price limit."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r187  # noqa: E402


def test_the_bar() -> None:
    assert r187.N_TESTS187 == 277
    assert abs(r187.ALPHA187 - 0.05 / 277) < 1e-12


def test_purchase_fills_on_a_locked_lower_close_and_sale_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    n = 12
    down = np.zeros((n, 1), bool)
    down[3, 0] = down[4, 0] = down[6, 0] = True
    d: dict[str, np.ndarray] = {"days": np.arange(n), "ret": np.full((n, 1), -0.01, np.float32),
                                "up": np.zeros((n, 1), bool), "down": down,
                                "value": np.full((n, 1), 1e8, np.float32)}  # fmt: skip
    monkeypatch.setattr(r187, "LOOK", 3)
    monkeypatch.setattr(r187, "MIN_TRADED", 2)
    assert r187.trades(d, 2) == [(0, 4, 7)]
