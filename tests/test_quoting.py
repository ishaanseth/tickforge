from __future__ import annotations

from itertools import pairwise

import numpy as np
import pytest

from tickforge import quoting

PARAMS = {"sigma": 0.02, "gamma": 0.1, "k": 100.0, "A": 2.0}


def test_glft_exact_is_symmetric_and_monotone() -> None:
    g = quoting.GLFTExact(Q=15, **PARAMS)
    bid, ask = g.stationary_quotes()
    # delta_b(q) = delta_a(-q)
    np.testing.assert_allclose(bid[:-1], ask[1:][::-1], rtol=1e-10)
    assert np.all(np.diff(bid[:-1]) > 0)  # longer inventory, less eager to buy
    assert np.all(np.diff(ask[1:]) < 0)


def test_glft_asymptotic_matches_exact_near_zero_inventory() -> None:
    g = quoting.GLFTExact(Q=30, **PARAMS)
    bid, ask = g.stationary_quotes()
    for q in range(-3, 4):
        b, a = quoting.glft_asymptotic(q, **PARAMS)
        assert b == pytest.approx(bid[q + 30], rel=0.01)
        assert a == pytest.approx(ask[q + 30], rel=0.01)


def test_finite_horizon_converges_to_stationary() -> None:
    g = quoting.GLFTExact(Q=10, **PARAMS)
    bs, _ = g.stationary_quotes()
    gaps = [np.nanmax(np.abs(g.quotes(tau)[0] - bs)) for tau in (1.0, 10.0, 100.0, 1000.0)]
    assert all(x >= y for x, y in pairwise(gaps))
    assert gaps[-1] < 1e-8


def test_glft_terminal_quotes_are_risk_neutral() -> None:
    # At tau = 0, v = 1 everywhere so every quote equals (1/gamma) ln(1 + gamma/k).
    g = quoting.GLFTExact(Q=5, **PARAMS)
    b, _ = g.quotes(0.0)
    np.testing.assert_allclose(b[:-1], np.log1p(0.1 / 100.0) / 0.1)


def test_avellaneda_stoikov_binding() -> None:
    b, a = quoting.avellaneda_stoikov(2.0, 0.02, 0.5, 50.0, 60.0)
    spread = 0.5 * 0.02**2 * 60 + 2 / 0.5 * np.log1p(0.5 / 50)
    assert b + a == pytest.approx(spread)
    assert b - a == pytest.approx(2 * 2.0 * 0.5 * 0.02**2 * 60)
