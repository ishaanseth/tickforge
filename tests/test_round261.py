"""Round 261: four intraday setups on Nifty and Bank Nifty futures."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r261  # noqa: E402


def day(times: list[int], o: list[float], h: list[float], low: list[float], c: list[float]) -> dict[str, np.ndarray]:
    n = len(times)
    return {"hhmm": np.array(times), "o": np.array(o), "h": np.array(h), "l": np.array(low), "c": np.array(c),
            "v": np.ones(n)}  # fmt: skip


def test_the_bar() -> None:
    assert r261.N_TESTS261 == 362


def test_orb_fills_at_the_level_after_the_range() -> None:
    times = [*range(916, 931), 931, 1515]
    n = len(times)
    o = [100.0] * n
    h = [101.0] * 15 + [102.0, 103.0]
    low = [99.0] * 15 + [100.0, 100.0]
    c = [100.0] * 15 + [101.5, 103.0]
    tr = r261.orb15(day(times, o, h, low, c))
    assert tr == [(101.0, 103.0)]


def test_gap_fade_exits_when_the_gap_fills() -> None:
    s = day([916, 920, 1000, 1515], [101.0] * 4, [101.0, 101.0, 100.5, 100.0], [100.5, 100.6, 99.9, 99.0],
            [101.0, 100.8, 100.0, 99.5])  # fmt: skip
    f = day([916, 920, 1000, 1515], [101.0] * 4, [101.0] * 4, [99.0] * 4, [101.2, 101.0, 100.2, 99.7])
    assert r261.gap_fade(s, f, 100.0) == [(-101.0, 100.2)]
