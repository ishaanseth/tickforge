"""Round 38: long-term losers on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r17  # noqa: E402
import r38  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def setup(rets: np.ndarray) -> tuple[r8.Panel, r8.Signals, r17.Months]:
    p = toy(rets)
    s = r8.signals(p)
    return p, s, r17.months(p, s)


def test_score_is_minus_the_return_over_months_t35_to_t12() -> None:
    rng = np.random.default_rng(0)
    p, s, mo = setup(rng.normal(0, 0.01, (1000, 3)))
    k = 40
    want = -(np.prod(1.0 + mo.ret[5:29], axis=0) - 1.0)  # rows k-35 = 5 to k-12 = 28
    assert r38.long_losers(p, s, mo, k) == pytest.approx(want)
    assert np.isnan(r38.long_losers(p, s, mo, 35)).all()  # month end 35 has only 35 months behind it
    assert np.isfinite(r38.long_losers(p, s, mo, 36)).all()


def test_too_few_valid_months_and_no_look_ahead() -> None:
    rng = np.random.default_rng(1)
    rets = rng.normal(0, 0.01, (1000, 3))
    p, s, mo = setup(rets)
    k = 40
    gap = rets.copy()
    gap[int(s.me[10]) + 1 : int(s.me[15]) + 1, 1] = np.nan  # five invalid months in the window
    p2, s2, mo2 = setup(gap)
    sc = r38.long_losers(p2, s2, mo2, k)
    assert np.isnan(sc[1])
    assert np.isfinite(sc[[0, 2]]).all()
    later = rets.copy()
    later[int(s.me[k - 12]) + 1 :] += 0.05  # the skipped 12 months and after
    p3, s3, mo3 = setup(later)
    assert r38.long_losers(p3, s3, mo3, k) == pytest.approx(r38.long_losers(p, s, mo, k))


def test_picks_the_biggest_losers_and_needs_2n_scores(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r8, "UNIVERSE", 3)
    rng = np.random.default_rng(2)
    rets = rng.normal(0, 0.005, (1000, 3))
    rets[:, 2] -= 0.002  # share 2 falls steadily
    p, s, mo = setup(rets)
    chosen = r38.picks38(p, s, mo, {"n": 1})
    assert min(k for k, t in enumerate(s.me) if int(t) in chosen) == 36
    assert all(sel.tolist() == [2] for sel in chosen.values())
    assert r38.picks38(p, s, mo, {"n": 2}) == {}  # 3 scored < 2 x 2


def test_bar_and_grid() -> None:
    assert r38.N_TESTS38 == 102
    assert pytest.approx(0.05 / 102) == r38.ALPHA38
    assert r38.GRID38 == [{"n": 20}, {"n": 40}]
