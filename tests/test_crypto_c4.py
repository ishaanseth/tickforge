"""Crypto round C4: the day before and the day of each announcement are held, nothing else."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c4


def test_holding_covers_the_day_before_and_the_day() -> None:
    d = np.array([20201104, 20201105, 20201106, 20210101])
    assert list(c4.holding(d, [20201105, 20210101])) == [1, 1, 0, 1]
