"""Round 47: residual momentum in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r47  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def test_score_window_skips_the_latest_month(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r47, "WINDOW", 50)
    monkeypatch.setattr(r47, "SKIP", 5)
    rng = np.random.default_rng(0)
    mkt = rng.normal(0, 0.01, 120)
    rets = rng.normal(0, 0.01, (120, 2)) + np.outer(mkt, [1.0, 2.0])
    p = toy(rets, mkt=mkt)
    i = 100
    x, y = mkt[46:96], rets[46:96, 1]  # 50 days ending 5 days before day 100
    beta, alpha = np.polyfit(x, y, 1)
    assert r47.resid_score(p, i, 1) == pytest.approx(alpha / (y - alpha - beta * x).std(ddof=2), rel=1e-4)
    later = rets.copy()
    later[96:] += 0.05
    assert r47.resid_score(toy(later, mkt=mkt), i, 1) == pytest.approx(r47.resid_score(p, i, 1))
    assert math.isnan(r47.resid_score(p, 54, 1))  # 55 days of history < 50 + 5 + 1
    assert math.isfinite(r47.resid_score(p, 55, 1))


def test_too_few_days_and_beta_does_not_count(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r47, "WINDOW", 50)
    monkeypatch.setattr(r47, "SKIP", 5)
    rng = np.random.default_rng(1)
    mkt = rng.normal(0, 0.01, 120)
    noise = rng.normal(0, 0.01, (120, 2))
    a = toy(noise + np.outer(mkt, [1.0, 1.0]), mkt=mkt)
    b = toy(noise + np.outer(mkt, [1.0, 3.0]), mkt=mkt)
    assert r47.resid_score(b, 100, 1) == pytest.approx(r47.resid_score(a, 100, 1), rel=1e-3, abs=1e-6)
    gaps = noise.copy()
    gaps[50:60, 0] = np.nan  # 10 of 50 days missing, under 90%
    assert math.isnan(r47.resid_score(toy(gaps, mkt=mkt), 100, 0))


def test_bar() -> None:
    assert r47.N_TESTS47 == 111
    assert pytest.approx(0.05 / 111) == r47.ALPHA47
    assert (r47.WINDOW, r47.SKIP, r47.MIN_SHARE) == (231, 21, 0.9)
