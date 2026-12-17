"""Round 23: frog-in-the-pan momentum on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r23  # noqa: E402

from tests.test_round8 import toy  # noqa: E402

N = 300


def four() -> np.ndarray:
    rets = np.zeros((N, 4))
    rets[:, 0] = 0.001  # a steady winner
    rets[150, 1] = 0.2  # one jump
    rets[:, 2] = -0.001  # a steady loser
    rets[:, 3] = np.tile([-0.001, -0.001, -0.001, 0.01], N // 4)  # a winner made of rare big up days
    return rets


def test_discreteness_by_how_the_move_came() -> None:
    p = toy(four())
    s = r8.signals(p)
    t = int(s.me[-2])
    pret, disc = r23.past_and_discreteness(p, s, t)
    assert pret[0] > 0 > pret[2]
    assert disc[0] == pytest.approx(-1.0)  # up every day
    assert disc[2] == pytest.approx(-1.0)  # down every day, a loser's sign turned around
    assert disc[3] == pytest.approx(0.5, abs=0.02)  # three down days in four, yet a winner
    assert -0.02 < disc[1] < 0  # one up day, the rest flat


def test_score_ranks_the_top_half_by_continuity() -> None:
    p = toy(four())
    s = r8.signals(p)
    t = int(s.me[-2])
    sc = r23.frog(p, s, t, {"n": 1})
    assert np.isnan(sc[[1, 2]]).all()  # bottom half by past return
    assert sc[0] == pytest.approx(1.0)
    assert sc[3] == pytest.approx(-0.5, abs=0.02)


def test_needs_closes_on_most_days() -> None:
    rets = four()
    rets[100:200, 0] = np.nan
    p = toy(rets)
    s = r8.signals(p)
    pret, disc = r23.past_and_discreteness(p, s, int(s.me[-2]))
    assert np.isnan(pret[0])
    assert np.isnan(disc[0])


def test_no_score_looks_ahead() -> None:
    rng = np.random.default_rng(1)
    rets = rng.normal(0, 0.01, (N, 6))
    p = toy(rets)
    s = r8.signals(p)
    t = int(s.me[-3])
    later = rets.copy()
    later[t + 1 :] = rng.normal(0.05, 0.01, (N - t - 1, 6))
    p2 = toy(later)
    s2 = r8.signals(p2)
    for q in r23.IDEAS23["frog"].grid:
        assert np.allclose(r23.frog(p, s, t, q), r23.frog(p2, s2, t, q), equal_nan=True)


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 87) == r23.ALPHA23
    assert r23.IDEAS23["frog"].grid == [{"n": 20}, {"n": 40}]
