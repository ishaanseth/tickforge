"""Round 46: residual momentum on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r46  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def setup(rets: np.ndarray, mkt: np.ndarray) -> tuple[r8.Panel, r8.Signals]:
    p = toy(rets, mkt=mkt)
    return p, r8.signals(p)


def test_score_is_intercept_over_residual_sd_on_the_window() -> None:
    rng = np.random.default_rng(0)
    mkt = rng.normal(0, 0.01, 600)
    rets = rng.normal(0, 0.01, (600, 3)) + np.outer(mkt, [0.5, 1.0, 1.5])
    p, s = setup(rets, mkt)
    k = 20
    a, b = int(s.me[k - 12]), int(s.me[k - 1])
    x, y = mkt[a + 1 : b + 1], rets[a + 1 : b + 1, 1]
    beta, alpha = np.polyfit(x, y, 1)
    e = y - alpha - beta * x
    assert r46.resid_mom(p, s, k)[1] == pytest.approx(alpha / e.std(ddof=2), rel=1e-4)
    assert np.isnan(r46.resid_mom(p, s, 11)).all()
    assert np.isfinite(r46.resid_mom(p, s, 12)).all()


def test_market_moves_do_not_count_and_no_look_ahead() -> None:
    rng = np.random.default_rng(1)
    mkt = rng.normal(0, 0.01, 600)
    noise = rng.normal(0, 0.01, (600, 2))
    rets = noise + np.outer(mkt, [1.0, 1.0])
    p, s = setup(rets, mkt)
    k = 20
    high_beta = noise + np.outer(mkt, [1.0, 3.0])  # share 1 now moves three times with the market
    p2, s2 = setup(high_beta, mkt)
    assert r46.resid_mom(p2, s2, k)[1] == pytest.approx(r46.resid_mom(p, s, k)[1], rel=1e-3, abs=1e-6)
    later = rets.copy()
    later[int(s.me[k - 1]) + 1 :] += 0.05  # the skipped month and after
    p3, s3 = setup(later, mkt)
    assert r46.resid_mom(p3, s3, k) == pytest.approx(r46.resid_mom(p, s, k))
    gaps = rets.copy()
    gaps[int(s.me[k - 12]) + 1 : int(s.me[k - 12]) + 40, 0] = np.nan  # too few days in the window
    p4, s4 = setup(gaps, mkt)
    sc = r46.resid_mom(p4, s4, k)
    assert np.isnan(sc[0])
    assert np.isfinite(sc[1])


def test_picks_steady_outperformers_and_bar(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r8, "UNIVERSE", 3)
    rng = np.random.default_rng(2)
    mkt = rng.normal(0, 0.01, 1000)
    rets = rng.normal(0, 0.005, (1000, 3)) + np.outer(mkt, [1.0, 1.0, 1.0])
    rets[:, 2] += 0.002  # share 2 beats the market steadily
    p, s = setup(rets, mkt)
    chosen = r46.picks46(p, s, {"n": 1})
    assert chosen
    assert all(sel.tolist() == [2] for sel in chosen.values())
    assert r46.picks46(p, s, {"n": 2}) == {}  # 3 scored < 2 x 2
    assert r46.N_TESTS46 == 110
    assert pytest.approx(0.05 / 110) == r46.ALPHA46
    assert r46.GRID46 == [{"n": 20}, {"n": 40}]
