"""Round 135: Nifty ETFs bought at a discount, hedged with Nifty futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r135  # noqa: E402


def test_the_bar() -> None:
    assert r135.N_TESTS135 == 225
    assert abs(r135.ALPHA135 - 0.05 / 225) < 1e-12


def test_etf_costs_use_the_etf_stt_rate() -> None:
    buy, sell = r135.etf_costs()
    assert math.isclose(sell - buy, r135.STT_ETF - r135.STAMP_ETF)


def test_a_close_copy_of_the_nifty_is_a_tracker_and_a_bad_day_blocks_it() -> None:
    rng = np.random.default_rng(0)
    n = rng.normal(0, 0.01, 200)
    r = n + rng.normal(0, 0.0005, 200)
    track, ok = r135.tracker_flags(r, n, np.full(200, 1e7))
    assert track[100:].all()
    assert ok.all()
    r[120] = n[120] + 0.05
    track, ok = r135.tracker_flags(r, n, np.full(200, 1e7))
    assert not ok[120]
    assert not track[120:141].any()
    assert not r135.tracker_flags(r, n, np.full(200, 1e6))[0].any()  # too little traded


def test_deviation_is_log_relative_level_less_its_mean() -> None:
    n = np.zeros(30)
    r = np.zeros(30)
    r[-1] = -0.01  # the ETF falls 1% against a flat index on the last day
    d = r135.deviation(r, n, np.ones(30, dtype=bool))
    assert math.isclose(d[-1], math.log(0.99) * (1 - 1 / 20))
