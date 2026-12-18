"""Round 39: long-term winners on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r17  # noqa: E402
import r38  # noqa: E402
import r39  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def setup(rets: np.ndarray) -> tuple[r8.Panel, r8.Signals, r17.Months]:
    p = toy(rets)
    s = r8.signals(p)
    return p, s, r17.months(p, s)


def test_score_is_round_38s_flipped() -> None:
    rng = np.random.default_rng(0)
    p, s, mo = setup(rng.normal(0, 0.01, (1000, 3)))
    for k in (35, 36, 40):
        a, b = r39.long_winners(p, s, mo, k), r38.long_losers(p, s, mo, k)
        assert np.allclose(a, -b, equal_nan=True)


def test_picks_the_biggest_winners(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r8, "UNIVERSE", 3)
    rng = np.random.default_rng(2)
    rets = rng.normal(0, 0.005, (1000, 3))
    rets[:, 0] += 0.002  # share 0 rises steadily
    p, s, mo = setup(rets)
    chosen = r39.picks39(p, s, mo, {"n": 1})
    assert min(k for k, t in enumerate(s.me) if int(t) in chosen) == 36
    assert all(sel.tolist() == [0] for sel in chosen.values())
    assert r39.picks39(p, s, mo, {"n": 2}) == {}


def test_bar_and_grid() -> None:
    assert r39.N_TESTS39 == 103
    assert pytest.approx(0.05 / 103) == r39.ALPHA39
    assert r39.GRID39 == [{"n": 20}, {"n": 40}]
