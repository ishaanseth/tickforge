"""Round 133: the trend factor."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r133  # noqa: E402


def test_the_bar() -> None:
    assert r133.N_TESTS133 == 223
    assert abs(r133.ALPHA133 - 0.05 / 223) < 1e-12


def test_ratios_are_moving_averages_over_todays_price() -> None:
    r = np.full(1100, 0.0)
    r[-1] = 1.0  # the price doubles on the last day
    p, ok = r133.price_index(r)
    a = r133.ratios(p, ok, len(r) - 1)
    assert a is not None
    assert math.isclose(a[0], (1 + 1 + 2) / 3 / 2)  # 3-day average over today's price
    ok2 = ok.copy()
    ok2[-200:] = False
    assert r133.ratios(p, ok2, len(r) - 1) is None  # no price today


def test_forecast_uses_only_past_spans() -> None:
    rng = np.random.default_rng(1)
    exps = list(range(14))
    syms = [f"S{i}" for i in range(60)]
    at = {e: {s: rng.normal(size=len(r133.LAGS)) for s in syms} for e in exps}
    rets = {e: {s: float(at[e][s][0]) for s in syms} for e in exps[:-1]}  # return = first ratio
    f = r133.forecasts(at, rets, exps, 13)
    assert all(math.isclose(f[s], float(at[13][s][0]), abs_tol=1e-9) for s in syms)
    assert r133.forecasts(at, rets, exps, 5) == {}  # fewer than 10 spans
