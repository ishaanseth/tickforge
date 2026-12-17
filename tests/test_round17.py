"""Round 17: same-calendar-month seasonality on round 8's machine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r17  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def setup(rets: np.ndarray) -> tuple[r8.Panel, r8.Signals, r17.Months]:
    p = toy(rets)
    s = r8.signals(p)
    return p, s, r17.months(p, s)


def test_monthly_returns_and_valid_months() -> None:
    rng = np.random.default_rng(0)
    rets = rng.normal(0, 0.01, (300, 2))
    rets[25:42, 1] = np.nan  # most of February 2008 (days 23 to 43) unpriced
    _, s, mo = setup(rets)
    a, b = int(s.me[0]), int(s.me[1])
    assert mo.ret[1, 0] == pytest.approx(np.prod(1 + rets[a + 1 : b + 1, 0]) - 1)
    assert mo.ok[1, 0]
    assert not mo.ok[1, 1]
    assert not mo.ok[0].any()


def test_same_month_reads_last_years_coming_month_only() -> None:
    rng = np.random.default_rng(1)
    rets = rng.normal(0, 0.01, (800, 3))
    *_, mo = setup(rets)
    k = 24  # month end k; the coming month is row 25, a year earlier row 13
    got = r17.same_month(mo, k, {"years": 1})
    assert got == pytest.approx(mo.ret[13])
    assert np.isnan(r17.same_month(mo, k, {"years": 5})).all()  # only 2 years behind it, 3 needed
    assert r17.same_month(mo, 36, {"years": 5}) == pytest.approx((mo.ret[25] + mo.ret[13] + mo.ret[1]) / 3)


def test_spread_is_same_month_less_the_other_months(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r17, "SPREAD_YEARS", 2)
    monkeypatch.setattr(r17, "SPREAD_SAME", 2)
    rng = np.random.default_rng(2)
    *_, mo = setup(rng.normal(0, 0.01, (800, 2)))
    k = 30
    same = [19, 7]
    other = [r for r in range(7, 31) if r not in same]
    want = mo.ret[same].mean(axis=0) - mo.ret[other].mean(axis=0)
    assert r17.seasonal_spread(mo, k, {}) == pytest.approx(want)


def test_no_score_looks_ahead() -> None:
    rng = np.random.default_rng(3)
    rets = rng.normal(0, 0.01, (900, 3))
    _, s, mo = setup(rets)
    k = 38
    later = rets.copy()
    later[int(s.me[k]) + 1 :] += 0.05
    _, _, mo2 = setup(later)
    for idea in r17.IDEAS17.values():
        for q in idea.grid:
            assert np.allclose(idea.score(mo, k, q), idea.score(mo2, k, q), equal_nan=True)


def test_months_with_too_few_scores_are_not_traded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r8, "UNIVERSE", 3)
    rng = np.random.default_rng(4)
    p, s, mo = setup(rng.normal(0, 0.01, (800, 3)))
    chosen = r17.picks17(p, s, mo, r17.IDEAS17["same_month"], {"years": 1, "n": 1})
    first = min(k for k, t in enumerate(s.me) if int(t) in chosen)
    assert first == 12  # the first month end with last year's coming month behind it
    assert r17.picks17(p, s, mo, r17.IDEAS17["same_month"], {"years": 1, "n": 2}) == {}  # 3 scored < 2 x 2


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 80) == r17.ALPHA17
    assert sum(len(i.grid) for i in r17.IDEAS17.values()) == 6
