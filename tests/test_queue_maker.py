"""The event-driven queue-aware maker: record layout, costs, and invariants on real data."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pytest

import tickforge as tf
from tickforge import _core, costs

from .conftest import real_events

H = 3_600_000_000_000
MIN = 60_000_000_000


def test_records_match_cpp() -> None:
    assert tf.QM_FILL_DTYPE.itemsize == _core.QM_FILL_SIZE
    assert tf.QM_MARK_DTYPE.itemsize == _core.QM_MARK_SIZE


def test_sec_fee_follows_the_published_dates() -> None:
    assert costs.sec_fee_rate("03272019") == 13.00e-6
    assert costs.sec_fee_rate("07302019") == 20.70e-6
    assert costs.sec_fee_rate("01302020") == 20.70e-6
    assert costs.sec_fee_rate("03022020") == 22.10e-6


def test_rebate_is_linear_in_volume(synth_events: npt.NDArray[np.void]) -> None:
    t0 = int(synth_events["ts"][0])
    t1 = int(synth_events["ts"][-1])
    base = tf.QueueMakerConfig(start_ns=t0, end_ns=t1, max_spread_ticks=5, liquidate_at_end=False)
    a = tf.run_queue_maker(synth_events, base)
    b = tf.run_queue_maker(synth_events, tf.QueueMakerConfig(**{**base.__dict__, "maker_rebate": 0.002}))
    assert a.volume == b.volume > 0
    assert b.pnl - a.pnl == pytest.approx(0.002 * a.volume)


@pytest.mark.realdata
@pytest.mark.parametrize("symbol", ["MSFT", "CSCO"])
def test_real_day_respects_the_inventory_cap(symbol: str) -> None:
    ev = real_events(symbol, "07302019")
    cfg = tf.QueueMakerConfig(start_ns=10 * H, end_ns=11 * H, max_inventory_lots=3, levels=2)
    r = tf.run_queue_maker(ev, cfg)
    f = r.fills
    assert len(f) > 0
    assert np.abs(f["inventory_after"]).max() <= 300
    assert np.all(f["price"] % 100 == 0)
    assert np.all((f["ts"] >= cfg.start_ns) & (f["ts"] < cfg.end_ns))
    assert r.final_inventory == f["inventory_after"][-1]
