from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pytest

import tickforge as tf
from tickforge import _core, hawkes
from tickforge.flow import DIM, FlowParams


def two_d() -> FlowParams:
    return FlowParams(
        mu=np.array([0.5, 0.8]),
        alpha=np.array([[1.2, 0.4], [0.7, 0.9]]),
        beta=np.full((2, 2), 3.0),
    )


def test_binding_loglik_matches_bruteforce() -> None:
    p = two_d()
    t, m = hawkes.simulate(p, 300.0, seed=1)
    fast = hawkes.loglik(p, t, m, 300.0)
    slow = _core.hawkes_loglik_bruteforce(p.mu, p.alpha.ravel(), p.beta.ravel(), t, m, 300.0)
    assert fast == pytest.approx(slow, rel=1e-10)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_mle_recovers_parameters(seed: int) -> None:
    p = two_d()
    t, m = hawkes.simulate(p, 5000.0, seed=seed)
    r = hawkes.fit(t, m, 5000.0, dim=2, beta_mode="shared")
    assert r.converged
    # ~13k events: tolerances are several standard errors wide.
    np.testing.assert_allclose(r.params.mu, p.mu, rtol=0.15)
    np.testing.assert_allclose(r.params.alpha, p.alpha, rtol=0.25, atol=0.05)
    assert r.params.beta[0, 0] == pytest.approx(3.0, rel=0.15)
    assert r.params.spectral_radius() < 1


def test_time_rescaling_accepts_true_model_rejects_poisson() -> None:
    p = two_d()
    t, m = hawkes.simulate(p, 3000.0, seed=9)
    ok = hawkes.ks_exponential(hawkes.compensator_increments(p, t, m))
    rates, _ = hawkes.fit_poisson(m, 3000.0, 2)
    pois = FlowParams(mu=rates, alpha=np.zeros((2, 2)), beta=np.ones((2, 2)))
    bad = hawkes.ks_exponential(hawkes.compensator_increments(pois, t, m))
    assert ok.pvalue > 0.01
    assert bad.pvalue < 1e-6


def test_monte_carlo_mean_count_converges_at_root_n() -> None:
    # 1-D Hawkes started empty: E[N(T)] = m_inf T + (mu - m_inf)(1 - e^{-(b-a)T})/(b-a),
    # m_inf = b mu / (b - a). The MC error of the sample mean must shrink like 1/sqrt(n).
    mu, a, b, T = 1.0, 2.0, 4.0, 20.0
    p = FlowParams(mu=np.array([mu]), alpha=np.array([[a]]), beta=np.array([[b]]))
    m_inf = b * mu / (b - a)
    expected = m_inf * T + (mu - m_inf) * (1 - np.exp(-(b - a) * T)) / (b - a)
    counts = np.array([len(hawkes.simulate(p, T, seed=s)[0]) for s in range(1, 1601)], dtype=float)
    se_small = counts[:100].std(ddof=1) / np.sqrt(100)
    se_large = counts.std(ddof=1) / np.sqrt(1600)
    assert abs(counts[:100].mean() - expected) < 4 * se_small
    assert abs(counts.mean() - expected) < 4 * se_large
    assert se_large / se_small == pytest.approx(0.25, rel=0.2)


def test_flow_from_tape_and_six_dim_fit(synth_tape: npt.NDArray[np.void]) -> None:
    t0 = tf._dtypes.OPEN_NS
    secs, marks = hawkes.flow_from_tape(synth_tape, t0, t0 + 600 * 10**9, top_only=False)
    assert np.all(np.diff(secs) > 0)
    assert set(np.unique(marks).tolist()) == set(range(DIM))
    r = hawkes.fit(secs, marks, 600.0, dim=DIM, beta_mode="shared")
    _, ll_pois = hawkes.fit_poisson(marks, 600.0, DIM)
    assert r.loglik > ll_pois  # clustering is real in the synthetic flow
    inc = hawkes.compensator_increments(r.params, secs, marks)
    pois = FlowParams(
        mu=np.bincount(marks, minlength=DIM) / 600.0, alpha=np.zeros((DIM, DIM)), beta=np.ones((DIM, DIM))
    )
    ks_hawkes = hawkes.ks_exponential(inc).statistic
    ks_pois = hawkes.ks_exponential(hawkes.compensator_increments(pois, secs, marks)).statistic
    assert ks_hawkes < ks_pois


def test_default_flow_is_stationary() -> None:
    p = tf.default_flow()
    assert p.spectral_radius() < 1
    assert np.all(p.stationary_rates() > p.mu)
