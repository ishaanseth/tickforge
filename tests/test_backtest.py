from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pytest

import tickforge as tf
from tickforge import analysis
from tickforge._dtypes import OPEN_NS

S = 10**9


# A non-trivial micro-price table (2 spread states x 4 imbalance buckets, $), antisymmetric.
MICRO = {"fair_adj": (-0.004, -0.001, 0.001, 0.004, -0.006, -0.002, 0.002, 0.006), "imb_bins": 4, "spread_states": 2}


def cfg(policy: tf.Policy, **kw: float) -> tf.BacktestConfig:
    extra: dict[str, object] = dict(MICRO) if policy == tf.Policy.MICRO_PRICE else {}
    return tf.BacktestConfig(start_ns=OPEN_NS, end_ns=OPEN_NS + 600 * S, policy=policy, **extra, **kw)  # type: ignore[arg-type]


@pytest.mark.parametrize("policy", list(tf.Policy))
def test_no_look_ahead_truncation(synth_events: npt.NDArray[np.void], policy: tf.Policy) -> None:
    full = tf.run_backtest(synth_events, cfg(policy, liquidate_at_end=False))
    cut = OPEN_NS + 300 * S
    trunc = tf.run_backtest(synth_events[synth_events["ts"] < cut], cfg(policy, liquidate_at_end=False))
    a = full.fills[full.fills["ts"] < cut]
    b = trunc.fills[trunc.fills["ts"] < cut]
    assert len(a) > 0
    assert np.array_equal(a, b)
    ma = full.marks[full.marks["ts"] < cut]
    mb = trunc.marks[trunc.marks["ts"] < cut]
    assert np.array_equal(ma[: len(mb)], mb)


def test_pnl_attribution_adds_up(synth_events: npt.NDArray[np.void]) -> None:
    r = tf.run_backtest(synth_events, cfg(tf.Policy.GLFT, maker_rebate=0.002))
    att = analysis.attribute_pnl(r)
    assert att.spread_capture + att.inventory + att.rebates - att.liquidation_cost == pytest.approx(att.total)
    assert att.spread_capture > 0  # passive fills are inside the mid by construction
    assert r.final_inventory == r.fills["inventory_after"][-1]


def test_latency_reduces_or_changes_fills(synth_events: npt.NDArray[np.void]) -> None:
    fast = tf.run_backtest(synth_events, cfg(tf.Policy.SYMMETRIC, latency_ns=0))
    slow = tf.run_backtest(synth_events, cfg(tf.Policy.SYMMETRIC, latency_ns=50_000_000))
    assert not np.array_equal(fast.fills, slow.fills)


def test_markouts_and_calibration(synth_tape: npt.NDArray[np.void], synth_events: npt.NDArray[np.void]) -> None:
    ms = analysis.mid_series(synth_tape)
    mo = analysis.market_orders(synth_tape)
    assert len(mo.ts) > 100
    assert np.nanmin(mo.depth) > 0  # an aggressor always reaches at least the touch
    fit = analysis.calibrate_fill_intensity(mo, 600.0, np.arange(0.005, 0.05, 0.01))
    assert fit.k > 0
    assert fit.A > 0
    r = tf.run_backtest(synth_events, cfg(tf.Policy.SYMMETRIC))
    mk = analysis.markouts(r, ms, [0.0, 1.0, 10.0])
    assert np.all(np.isfinite(mk))
    assert mk[0] > 0  # at the instant of the fill we are on the right side of mid
