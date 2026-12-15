from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pytest

import tickforge as tf
from tickforge._dtypes import OPEN_NS, SELL
from tickforge.execution import ACModel, integer_schedule

M = ACModel(X=100_000, T=1800.0, N=30, sigma=0.02, eta=0.05, epsilon=0.005)


def test_schedule_sums_to_target() -> None:
    for lam in (0.0, 1e-6, 1e-4, 1e-2):
        assert M.trades(lam).sum() == pytest.approx(M.X)
        h = M.holdings(lam)
        assert h[0] == pytest.approx(M.X)
        assert h[-1] == pytest.approx(0.0, abs=1e-6)
        assert np.all(np.diff(h) <= 1e-9)


def test_zero_risk_aversion_is_twap() -> None:
    np.testing.assert_allclose(M.trades(1e-14), np.full(M.N, M.X / M.N), rtol=1e-6)


def test_frontier_trades_cost_for_risk() -> None:
    lams = np.logspace(-8, -3, 12)
    cost, std = M.frontier(lams)
    assert np.all(np.diff(cost) > 0)
    assert np.all(np.diff(std) < 0)
    # Convex frontier: slope dE/dStd is increasingly negative along decreasing std.
    slope = np.diff(cost) / np.diff(std)
    assert np.all(np.diff(slope) < 0)


def test_integer_schedule_keeps_total() -> None:
    s = integer_schedule(M.trades(1e-4), lot=100)
    assert s.sum() == 100_000
    assert np.all(s % 100 == 0)


def test_schedule_execution_against_book(synth_events: npt.NDArray[np.void]) -> None:
    times = OPEN_NS + np.arange(1, 11) * 30 * 10**9
    small = tf.run_schedule(synth_events, SELL, times, np.full(10, 100))
    big = tf.run_schedule(synth_events, SELL, times, np.full(10, 3000))
    assert np.all(small["filled"] == 100)
    # Selling into bids: never above the best bid; bigger slices walk deeper.
    assert np.all(small["avg_price"] <= small["best"] + 1e-12)
    assert np.all(big["avg_price"] <= small["avg_price"] + 1e-12)
    assert big["levels"].mean() > small["levels"].mean()
