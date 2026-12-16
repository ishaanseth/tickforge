from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pytest

import tickforge as tf
from tickforge import analysis as an
from tickforge import execution as ex
from tickforge import forecast as fcst
from tickforge import hawkes
from tickforge import microstructure as mstr
from tickforge import queue_reactive as qr
from tickforge import survival as sv
from tickforge._dtypes import ADD, BUY, EVENT_DTYPE, EXECUTE, OPEN_NS, SELL

S = 10**9
Records = npt.NDArray[np.void]


def ev(ts: int, oid: int, typ: int, side: int, price: float, qty: int) -> tuple[object, ...]:
    return (ts, oid, 0, round(price * 10_000), qty, typ, side, 0, 0)


def hand_events() -> Records:
    rows = [
        ev(OPEN_NS + S, 1, ADD, BUY, 10.00, 100),
        ev(OPEN_NS + S, 2, ADD, SELL, 10.01, 100),
        ev(OPEN_NS + S + S // 2, 3, ADD, BUY, 10.00, 50),
        ev(OPEN_NS + 2 * S + S // 2, 2, EXECUTE, SELL, 0.0, 30),
    ]
    return np.array(rows, dtype=EVENT_DTYPE)


def test_grid_book_ofi_and_state_by_hand() -> None:
    gb = mstr.grid_book(hand_events(), OPEN_NS, OPEN_NS + 3 * S, S, levels=2)
    # Rows end at 09:30:01, :02, :03. Opening both sides nets to zero; the extra bid
    # adds +50; executing 30 against the ask adds +30.
    np.testing.assert_array_equal(gb.ofi[:, 0], [0, 50, 30])
    assert gb.buy_volume.tolist() == [0, 0, 30]
    assert gb.mid[-1] == pytest.approx(10.005)
    assert gb.imbalance(0)[-1] == pytest.approx(150 / 220)
    assert np.isnan(gb.mid[0])  # empty book before the first add


def test_aggregate_sums_flows_and_keeps_last_book(synth_events: Records) -> None:
    gb = mstr.grid_book(synth_events, OPEN_NS, OPEN_NS + 300 * S, S // 10, 5)
    ag = mstr.aggregate(gb, 10)
    coarse = mstr.grid_book(synth_events, OPEN_NS, OPEN_NS + 300 * S, S, 5)
    np.testing.assert_allclose(ag.ofi, coarse.ofi[: len(ag.ofi)])
    np.testing.assert_array_equal(ag.bid_sz, coarse.bid_sz[: len(ag.ofi)])


def test_ofi_explains_synthetic_mid_changes(synth_events: Records) -> None:
    gb = mstr.grid_book(synth_events, OPEN_NS, OPEN_NS + 600 * S, S, 10)
    m = mstr.fit_ofi_model(gb, 10)
    assert mstr.ofi_r2(m, gb, "all") >= mstr.ofi_r2(m, gb, "level1") - 1e-9
    # The synthetic book is deep and its mid mostly moves on deeper-level flow, so
    # level-1 OFI alone explains little there; ten levels together explain a lot.
    assert mstr.ofi_r2(m, gb, "all") > 0.3
    assert mstr.ofi_r2(m, gb, "integrated") > mstr.ofi_r2(m, gb, "level1") > 0
    assert m.weights.sum() == pytest.approx(1.0)


def test_microprice_is_antisymmetric(synth_events: Records) -> None:
    gb = mstr.grid_book(synth_events, OPEN_NS, OPEN_NS + 600 * S, S // 10, 1)
    mp = mstr.fit_microprice(gb, n_imb=6, n_spread=3)
    seen = (mp.counts > 0) & (mp.counts[:, ::-1] > 0)
    np.testing.assert_allclose(mp.adj_ticks[seen], -mp.adj_ticks[:, ::-1][seen], atol=1e-9)
    table = mp.table_dollars()
    assert table.shape == (18,)


def markov_signs(n: int, p_same: float, seed: int) -> npt.NDArray[np.int8]:
    rng = np.random.default_rng(seed)
    flip = rng.random(n) > p_same
    e = np.where(np.cumsum(flip) % 2 == 0, 1, -1).astype(np.int8)
    return e


def test_sign_autocorrelation_matches_markov_chain() -> None:
    e = markov_signs(400_000, 0.8, 1)
    C = mstr.sign_autocorrelation(e, 5)
    np.testing.assert_allclose(C[1:], 0.6 ** np.arange(1, 6), atol=0.01)


def test_propagator_recovers_transient_kernel() -> None:
    n = 300_000
    e = markov_signs(n, 0.7, 2).astype(float)
    g = np.array([0.010, -0.004, -0.002])
    rng = np.random.default_rng(3)
    r = np.convolve(e, g)[:n] + rng.normal(0, 0.005, n)
    m = 100 + np.concatenate([[0.0], np.cumsum(r)])[:n]
    mo = an.MarketOrders(np.arange(n, dtype=np.int64), e.astype(np.int8), np.ones(n, np.int64), np.zeros(n), m)
    P = mstr.fit_propagator(mo, 6)
    np.testing.assert_allclose(P.g[:3], g, atol=4e-4)
    np.testing.assert_allclose(P.g[3:], 0, atol=4e-4)
    np.testing.assert_allclose(P.G[3], g.sum(), atol=6e-4)


def test_noise_robust_variance_removes_iid_noise() -> None:
    rng = np.random.default_rng(4)
    n, T = 200_000, 20_000.0
    sigma = 0.0004  # per sqrt(s), log price
    x = np.cumsum(rng.normal(0, sigma * np.sqrt(T / n), n))
    noisy = x + rng.normal(0, 2e-4, n)
    ts = (OPEN_NS + np.linspace(0, T, n) * S).astype(np.int64)
    ms = an.MidSeries(ts, 100 * np.exp(noisy))
    v = mstr.noise_robust_variance(ms, int(ts[0]), int(ts[-1]) + 1)
    iv = sigma**2 * T
    assert v.rv_all > 5 * iv  # tick-by-tick RV is dominated by noise
    assert v.tsrv == pytest.approx(iv, rel=0.15)
    assert v.realized_kernel == pytest.approx(iv, rel=0.15)


def test_kaplan_meier_and_aalen_johansen_by_hand() -> None:
    lt = sv.Lifetimes(
        np.array([1.0, 2.0, 3.0, 4.0]),
        np.array([sv.FILL, sv.CENSORED, sv.FILL, sv.FILL], dtype=np.int8),
        np.zeros(4),
        np.ones(4),
        np.zeros(4, dtype=np.uint8),
    )
    km = sv.kaplan_meier_fill(lt)
    np.testing.assert_allclose(km([0.5, 1, 2.5, 3, 4]), [1, 0.75, 0.75, 0.375, 0.0])
    lt2 = sv.Lifetimes(
        np.array([1.0, 2.0, 3.0]),
        np.array([sv.FILL, sv.CANCEL, sv.FILL], dtype=np.int8),
        np.zeros(3),
        np.ones(3),
        np.zeros(3, dtype=np.uint8),
    )
    cr = sv.aalen_johansen(lt2)
    t = np.array([1.0, 2.0, 3.0])
    np.testing.assert_allclose(cr.fill(t), [1 / 3, 1 / 3, 2 / 3])
    np.testing.assert_allclose(cr.cancel(t), [0, 1 / 3, 1 / 3])
    np.testing.assert_allclose(cr.fill(t) + cr.cancel(t) + cr.survival(t), 1.0)
    # KM treats the cancel as censoring and therefore overstates fills.
    assert 1 - sv.kaplan_meier_fill(lt2)(3.0) > cr.fill(3.0)


def test_order_lifetimes_on_synthetic_tape(synth_tape: Records) -> None:
    lt = sv.order_lifetimes(synth_tape, OPEN_NS, OPEN_NS + 600 * S)
    assert len(lt.outcome) > 100
    assert np.all(lt.duration_s >= 0)
    assert {int(x) for x in np.unique(lt.outcome)} <= {sv.CENSORED, sv.FILL, sv.CANCEL}
    cr = sv.aalen_johansen(lt)
    end = float(lt.duration_s.max())
    # Window-end censoring removes orders from the risk set, so the incidence is at
    # least the raw share of fills, and the three probabilities still add up to one.
    assert cr.fill(end) >= np.mean(lt.outcome == sv.FILL) - 1e-12
    assert cr.fill(end) + cr.cancel(end) + cr.survival(end) == pytest.approx(1.0)


def test_queue_reactive_calibration_and_simulation(synth_tape: Records) -> None:
    mdl = qr.calibrate(synth_tape, OPEN_NS, OPEN_NS + 600 * S, bin_shares=200, bins=10, tick=0.01)
    assert np.all(mdl.rates >= 0)
    assert 0 <= mdl.theta <= 1
    if mdl.time_in_bin.sum() == 0 or len(mdl.reinit_new) == 0:
        pytest.skip("synthetic tape never sits at a one-tick spread long enough")
    a = mdl.simulate(600.0, 1.0, seed=1)
    b = mdl.simulate(600.0, 1.0, seed=1)
    np.testing.assert_array_equal(a["mid"], b["mid"])
    assert len(a["mid"]) == 601


def test_sumexp_fit_recovers_and_passes_ks() -> None:
    p = hawkes.SumExpParams(
        betas=np.array([1.0, 50.0]),
        mu=np.array([0.4, 0.6]),
        alpha=np.array([[[0.2, 0.15], [0.05, 0.05]], [[0.1, 0.05], [0.15, 0.2]]]),
    )
    t, m = hawkes.sumexp_simulate(p, 8000.0, seed=5)
    fit = hawkes.fit_sumexp(t, m, 8000.0, 2, betas=[1.0, 50.0])
    assert fit.converged
    np.testing.assert_allclose(fit.params.branching_matrix(), p.branching_matrix(), atol=0.06)
    ks = hawkes.ks_exponential(hawkes.sumexp_compensator_increments(fit.params, t, m))
    assert ks.pvalue > 0.01


def test_transient_schedules() -> None:
    t = np.linspace(0, 600, 21)
    k = ex.DecayKernel("exponential", 1e-5, 60.0)
    s = ex.optimal_transient_schedule(k, 10_000, t)
    assert s.trades.sum() == pytest.approx(10_000)
    assert s.min_eigenvalue > 0
    # Obizhaeva-Wang: blocks at both ends, flat in between.
    assert s.trades[0] == pytest.approx(s.trades[-1], rel=1e-8)
    np.testing.assert_allclose(s.trades[1:-1], s.trades[1], rtol=1e-6)
    assert s.trades[0] > s.trades[1]
    twap = np.full(len(t), 10_000 / len(t))
    assert s.cost <= ex.transient_cost(k, t, twap) + 1e-12
    lags = np.linspace(1, 100, 50)
    kp = ex.DecayKernel("power", 2e-5, 1.0, 0.4)
    fit = ex.fit_decay_kernel(lags, kp(lags), "power", tau0_s=1.0)
    assert fit.exponent == pytest.approx(0.4, rel=1e-6)
    assert pytest.approx(2e-5, rel=1e-6) == fit.G0


def test_micro_price_policy_config(synth_events: Records) -> None:
    base = tf.BacktestConfig(OPEN_NS + 30 * S, OPEN_NS + 300 * S, policy=tf.Policy.GLFT, sigma_init=0.02, k=50, A=1)
    zero = tf.BacktestConfig(
        **{**base.__dict__, "policy": tf.Policy.MICRO_PRICE, "fair_adj": (0.0,) * 6, "imb_bins": 3, "spread_states": 2}
    )
    a, b = tf.run_backtest(synth_events, base), tf.run_backtest(synth_events, zero)
    assert a.pnl == pytest.approx(b.pnl)
    assert len(a.fills) == len(b.fills)
    bad = tf.BacktestConfig(**{**zero.__dict__, "fair_adj": (0.0,) * 5})
    with pytest.raises(ValueError, match="fair_adj table"):
        tf.run_backtest(synth_events, bad)


def test_forecast_features_use_only_the_past(synth_events: Records) -> None:
    gb = mstr.grid_book(synth_events, OPEN_NS, OPEN_NS + 600 * S, S // 4, 5)
    full = fcst.make_dataset(gb, horizon=8, lags=(1, 4, 20))
    cut = 1500
    part = fcst.make_dataset(gb.slice(slice(0, cut)), horizon=8, lags=(1, 4, 20))
    common = np.intersect1d(full.rows, part.rows)
    assert len(common) > 1000
    fx = full.X[np.searchsorted(full.rows, common)]
    px = part.X[np.searchsorted(part.rows, common)]
    np.testing.assert_allclose(fx, px)
    assert set(np.unique(full.y)) <= {fcst.DOWN, fcst.FLAT, fcst.UP}
    assert fcst.lob_tensor(gb).shape == (len(gb.ts), 20)


def test_power_law_fit_keeps_noisy_tail_unbiased() -> None:
    lags = np.arange(1, 2001, dtype=float)
    rng = np.random.default_rng(3)
    vals = 0.4 * lags**-0.5 + rng.normal(0.0, 0.01, lags.size)
    fit = mstr.fit_power_law(lags, vals)
    assert abs(fit.exponent - 0.5) < 0.05
