from __future__ import annotations

from pathlib import Path

import numpy as np
import numpy.typing as npt

import tickforge as tf
from tickforge import _core
from tickforge._dtypes import ADD, BUY, EXECUTE, SELL


def test_dtypes_match_cpp_records() -> None:
    assert tf.EVENT_DTYPE.itemsize == _core.EVENT_SIZE == 48
    assert tf.TAPE_DTYPE.itemsize == _core.TAPE_SIZE == 96
    assert tf.FILL_DTYPE.itemsize == _core.FILL_SIZE
    assert tf.MARK_DTYPE.itemsize == _core.MARK_SIZE
    assert tf.SLICE_DTYPE.itemsize == _core.SLICE_SIZE


def test_synthetic_replay_invariants(synth_events: npt.NDArray[np.void]) -> None:
    stats, tape = tf.replay(synth_events)
    for key in (
        "unknown_refs",
        "duplicate_adds",
        "over_executions",
        "over_cancels",
        "exec_not_at_best",
        "exec_not_at_front",
        "crossed_events_regular",
        "non_monotonic_ts",
    ):
        assert stats[key] == 0, key
    assert stats["conserved"] is True
    assert len(tape) == stats["events"] + stats["replaces"]
    assert np.all(np.diff(synth_events["ts"]) >= 0)


def test_synthetic_is_deterministic() -> None:
    a = tf.SyntheticMarket(horizon_s=30, seed=3).generate()
    b = tf.SyntheticMarket(horizon_s=30, seed=3).generate()
    c = tf.SyntheticMarket(horizon_s=30, seed=4).generate()
    assert np.array_equal(a, b)
    assert not np.array_equal(a[:1000], c[:1000])


def test_event_file_round_trip(tmp_path: Path, synth_events: npt.NDArray[np.void]) -> None:
    p = tmp_path / "x.tfev"
    tf.write_events(p, synth_events)
    assert p.stat().st_size == 48 * len(synth_events)
    back = tf.read_events(p)
    assert np.array_equal(back, synth_events)


def test_book_snapshots_are_sorted_and_uncrossed(synth_events: npt.NDArray[np.void]) -> None:
    grid = tf._dtypes.OPEN_NS + np.arange(1, 600) * 1_000_000_000
    snap = tf.book_snapshots(synth_events, grid, levels=3)
    bid_px, ask_px = snap[:, 0:3], snap[:, 6:9]
    assert np.all(bid_px[:, 0] > 0)
    assert np.all(ask_px[:, 0] > 0)  # the generator never leaves a side empty
    assert np.all(bid_px[:, 0] < ask_px[:, 0])
    full = np.all(bid_px > 0, axis=1) & np.all(ask_px > 0, axis=1)  # zero-padded when shallower
    assert np.all(np.diff(bid_px[full], axis=1) < 0)  # strictly decreasing bids
    assert np.all(np.diff(ask_px[full], axis=1) > 0)


def test_matching_engine_binding() -> None:
    m = _core.MatchingEngine()
    assert m.submit_limit(1, SELL, 1000, 100) == (100, [])
    rested, fills = m.submit_limit(2, BUY, 1000, 150)
    assert rested == 50
    assert fills == [(1, 1000, 100)]
    assert m.best_bid() == 1000
    assert m.best_ask() is None


def test_tape_types(synth_tape: npt.NDArray[np.void]) -> None:
    types = set(np.unique(synth_tape["type"]).tolist())
    assert {ADD, EXECUTE} <= types
