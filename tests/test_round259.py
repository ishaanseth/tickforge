"""Round 259: open equals high and open equals low on stock futures."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r259  # noqa: E402


def test_the_bar() -> None:
    assert r259.N_TESTS259 == 356


def test_signals_and_holding() -> None:
    z = {"open": np.array([[100.0, 100.0, 100.0]]), "high": np.array([[100.0, 103.0, 102.0]]),
         "low": np.array([[97.0, 100.0, 99.0]]), "close": np.array([[98.0, 102.0, 101.0]])}  # fmt: skip
    assert list(r259.signals(z)[0]) == [-1.0, 1.0, 0.0]
    sig = np.array([[1.0], [0.0], [0.0]])
    p = r259.positions(sig, np.ones((3, 1), dtype=bool), 2)
    assert list(p[:, 0]) == [1.0, 1.0, 0.0]
