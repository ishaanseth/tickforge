"""Round 116: physical momentum."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r116  # noqa: E402


def test_the_bar() -> None:
    assert r116.N_TESTS116 == 203
    assert abs(r116.ALPHA116 - 0.05 / 203) < 1e-12


def test_quiet_blocks_weigh_more() -> None:
    n = r116.BLOCK * r116.BLOCKS
    ret = np.zeros(n)
    ret[0] = 0.10  # the first block rises 10%; the price level then stays at 1.1
    value = np.full(n, 1.1)  # one share a day at a level of 1.1 in the first block
    value[r116.BLOCK :] = 1.1 * 3.0  # later blocks trade three times the shares of the first
    got = r116.physical_momentum(ret, value)
    w = np.array([1.0] + [1 / 3.0] * 5)
    assert math.isclose(got, math.log(1.1) * w[0] / w.sum(), rel_tol=1e-9)


def test_a_block_with_too_few_returns_drops_the_share() -> None:
    n = r116.BLOCK * r116.BLOCKS
    ret = np.zeros(n)
    ret[:10] = np.nan
    assert math.isnan(r116.physical_momentum(ret, np.ones(n)))
