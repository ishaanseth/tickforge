"""Round 185: shares that close locked at their upper price limit."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import lim185  # noqa: E402
import r185  # noqa: E402


def test_the_bar() -> None:
    assert r185.N_TESTS185 == 275
    assert abs(r185.ALPHA185 - 0.05 / 275) < 1e-12


def test_locked() -> None:
    assert lim185.locked(0.05, 105.0, 105.0, 1.0)
    assert not lim185.locked(0.05, 105.0, 105.5, 1.0)
    assert not lim185.locked(0.035, 103.5, 103.5, 1.0)
    assert lim185.locked(-0.0998, 90.02, 90.02, -1.0)


def test_trades_skip_a_locked_next_close(monkeypatch: pytest.MonkeyPatch) -> None:
    n = 12
    ret = np.full((n, 1), 0.01, np.float32)
    up = np.zeros((n, 1), bool)
    d: dict[str, np.ndarray] = {"days": np.arange(n), "ret": ret, "up": up, "down": np.zeros((n, 1), bool),
         "value": np.full((n, 1), 1e8, np.float32)}  # fmt: skip
    monkeypatch.setattr(r185, "LOOK", 3)
    monkeypatch.setattr(r185, "MIN_TRADED", 2)
    up[3, 0] = up[4, 0] = True
    assert r185.trades(d, 2) == [(0, 5, 7)]
