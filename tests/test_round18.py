"""Round 18: volume shocks on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r18  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def test_ratio_compares_recent_trading_with_the_days_before() -> None:
    n = 200
    value = np.ones((n, 3))
    value[-5:, 0] = 4.0  # four times the usual trading in the last 5 days
    value[-5:, 1] = 0.5
    p = toy(np.zeros((n, 3)), value)
    s = r8.signals(p)
    t = n - 1
    got = r18.volume_shock(p, s, t, {"window": 5})
    assert got == pytest.approx([3.0, -0.5, 0.0])
    assert r18.neglected(p, s, t, {})[1] == pytest.approx(-(1 / 20 * (15 + 2.5) - 1))
    assert np.isnan(r18.volume_shock(p, s, 100, {"window": 5})).all()  # not 125 days behind it


def test_ratio_needs_closes_in_both_windows() -> None:
    n = 200
    rets = np.zeros((n, 2))
    rets[-3:, 0] = np.nan  # 2 of the last 5 days priced
    rets[60:100, 1] = np.nan  # a third of the base window unpriced
    p = toy(rets)
    s = r8.signals(p)
    got = r18.volume_shock(p, s, n - 1, {"window": 5})
    assert np.isnan(got).all()


def test_no_score_looks_ahead() -> None:
    rng = np.random.default_rng(0)
    value = rng.uniform(1, 2, (300, 4))
    p = toy(rng.normal(0, 0.01, (300, 4)), value)
    s = r8.signals(p)
    t = int(s.me[-2])
    later = value.copy()
    later[t + 1 :] *= 10
    p2 = toy(rng.normal(0, 0.01, (300, 4)), later)
    p2.ret[: t + 1], p2.close[: t + 1] = p.ret[: t + 1], p.close[: t + 1]
    s2 = r8.signals(p2)
    for idea in r18.IDEAS18.values():
        for q in idea.grid:
            assert np.allclose(idea.score(p, s, t, q), idea.score(p2, s2, t, q), equal_nan=True)


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 82) == r18.ALPHA18
    assert sum(len(i.grid) for i in r18.IDEAS18.values()) == 6
