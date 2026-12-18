"""Round 49: residual reversal in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r49  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def test_score_uses_the_window_beta_on_the_recent_days(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r49, "WINDOW", 50)
    monkeypatch.setattr(r49, "RECENT", 5)
    monkeypatch.setattr(r49, "MIN_RECENT", 4)
    rng = np.random.default_rng(0)
    mkt = rng.normal(0, 0.01, 120)
    rets = rng.normal(0, 0.01, (120, 2)) + np.outer(mkt, [1.0, 2.0])
    p = toy(rets, mkt=mkt)
    i = 100
    x, y = mkt[46:96], rets[46:96, 1]  # 50 days ending 5 days before day 100
    beta, alpha = np.polyfit(x, y, 1)
    sd = (y - alpha - beta * x).std(ddof=2)
    want = -(rets[96:101, 1] - beta * mkt[96:101]).sum() / sd
    assert r49.reversal_score(p, i, 1) == pytest.approx(want, rel=1e-4)
    fell = rets.copy()
    fell[98, 1] -= 0.05  # a fall in the recent days raises the score
    assert r49.reversal_score(toy(fell, mkt=mkt), i, 1) > r49.reversal_score(p, i, 1)
    assert math.isnan(r49.reversal_score(p, 53, 1))  # 54 days of history < 50 + 5
    assert math.isfinite(r49.reversal_score(p, 54, 1))


def test_beta_does_not_count_and_gaps_do(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r49, "WINDOW", 50)
    monkeypatch.setattr(r49, "RECENT", 5)
    monkeypatch.setattr(r49, "MIN_RECENT", 4)
    rng = np.random.default_rng(1)
    mkt = rng.normal(0, 0.01, 120)
    noise = rng.normal(0, 0.01, (120, 2))
    rets = noise + np.outer(mkt, [1.0, 1.0])
    steep = noise + np.outer(mkt, [1.0, 3.0])
    a, b = r49.reversal_score(toy(rets, mkt=mkt), 100, 1), r49.reversal_score(toy(steep, mkt=mkt), 100, 1)
    assert b == pytest.approx(a, rel=1e-3, abs=1e-6)
    gaps = rets.copy()
    gaps[97:99, 0] = np.nan  # 3 of 5 recent days, under 4
    assert math.isnan(r49.reversal_score(toy(gaps, mkt=mkt), 100, 0))
    gaps = rets.copy()
    gaps[50:60, 0] = np.nan  # 10 of 50 window days missing, under 90%
    assert math.isnan(r49.reversal_score(toy(gaps, mkt=mkt), 100, 0))


def test_bar() -> None:
    assert r49.N_TESTS49 == 113
    assert pytest.approx(0.05 / 113) == r49.ALPHA49
    assert (r49.WINDOW, r49.RECENT, r49.MIN_SHARE, r49.MIN_RECENT) == (231, 21, 0.9, 18)
