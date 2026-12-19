"""Round 78: weekly reversal in stock futures."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r78  # noqa: E402
from r10 import side_cost10  # noqa: E402


def _panel(ret: np.ndarray, roll: list[bool] | None = None) -> r78.Panel:
    n = len(ret)
    rl = np.array(roll if roll is not None else [False] * n)
    return r78.Panel(np.arange(20300101, 20300101 + n), [f"S{k}" for k in range(ret.shape[1])], ret, np.zeros(n), rl)


def test_scores_need_every_day_of_the_lookback() -> None:
    ret = np.array([[0.01, 0.02], [0.01, np.nan], [0.01, 0.03]])
    sc = r78.scores(_panel(ret), "reversal", 2)
    assert np.isnan(sc[:2]).all()
    assert np.isclose(sc[2, 0], 0.02)
    assert np.isnan(sc[2, 1])
    assert r78.N_TESTS78 == 155


def test_losers_are_bought_from_the_next_close() -> None:
    sc = np.array([[-0.1, 0.2, 0.0, 0.1], [np.nan] * 4, [np.nan] * 4])
    pos = r78.positions(sc, 2, 1)
    assert pos[0].tolist() == [0, 0, 0, 0]
    assert pos[1].tolist() == [1.0, -1.0, 0.0, 0.0]
    assert pos[2].tolist() == [1.0, -1.0, 0.0, 0.0]  # held for the lookback


def test_too_few_names_means_flat() -> None:
    pos = r78.positions(np.array([[0.1, np.nan, np.nan], [0.0, 0.0, 0.0]]), 1, 1)
    assert not pos[1].any()


def test_costs_on_trades_and_on_rolls() -> None:
    ret = np.zeros((3, 2))
    pos = np.array([[0.0, 0.0], [1.0, -1.0], [1.0, -1.0]])
    c = side_cost10() / 2
    net = r78.daily_net(_panel(ret, [False, False, True]), pos)
    assert np.isclose(net[1], -2 * c)
    assert np.isclose(net[2], -4 * c)


def test_betas_use_only_earlier_days() -> None:
    rng = np.random.default_rng(1)
    m = rng.normal(0, 0.01, 300)
    ret = (2 * m)[:, None].copy()
    p = r78.Panel(np.arange(300), ["A"], ret, m, np.zeros(300, dtype=bool))
    b = r78.betas(p)
    assert np.isnan(b[r78.BETA_MIN - 1, 0])
    assert np.isclose(b[-1, 0], 2.0)
