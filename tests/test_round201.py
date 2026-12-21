"""Round 201: the month's losers in stock futures over the next month's first week."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r201  # noqa: E402


def test_the_bar() -> None:
    assert r201.N_TESTS201 == 291
    assert abs(r201.ALPHA201 - 0.05 / 291) < 1e-12


def test_month_ends() -> None:
    days = np.array([20200130, 20200131, 20200203, 20200228, 20200302])
    assert r201.month_ends(days) == [1, 3, 4]


def test_contract_after() -> None:
    rows = np.array([[20200130.0, 1.0, 1.0, 1.0, 0.0], [20200227.0, 2.0, 2.0, 1.0, 0.0]])
    row = r201.contract_after(rows, 20200205)
    assert row is not None
    assert row[0] == 20200227.0
    assert r201.contract_after(rows, 20200301) is None
