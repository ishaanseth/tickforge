"""Invariants on the real Nasdaq ITCH extracts. Skipped for any file that `make data-study` has not produced."""

from __future__ import annotations

import pytest

import tickforge as tf

from .conftest import real_events

pytestmark = pytest.mark.realdata


@pytest.mark.parametrize("date", ["07302019", "08302019"])
@pytest.mark.parametrize("symbol", ["AAPL", "MSFT", "INTC", "CSCO"])
def test_real_replay_invariants(symbol: str, date: str) -> None:
    ev = real_events(symbol, date)
    stats, _ = tf.replay(ev, tape=False)
    assert stats["unknown_refs"] == 0
    assert stats["duplicate_adds"] == 0
    assert stats["over_executions"] == 0
    assert stats["over_cancels"] == 0
    assert stats["exec_not_at_best"] == 0  # a visible execution always hits the best price
    assert stats["crossed_events_regular"] == 0
    assert stats["non_monotonic_ts"] == 0
    assert stats["conserved"] is True
