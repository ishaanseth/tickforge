"""Round 6: carrying closes forward, costs, the two-day wait, the futures roll, and no look-ahead for every idea."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common as c  # noqa: E402
import r6  # noqa: E402

N = 1150


def weekdays(start: date, n: int) -> np.ndarray:
    out: list[int] = []
    d = start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(c.to_int(d))
        d += timedelta(days=1)
    return np.array(out, dtype=np.int64)


def walk(rng: np.random.Generator, n: int, level: float = 1000.0, vol: float = 0.012) -> np.ndarray:
    out: np.ndarray = level * np.cumprod(1 + rng.normal(0.0003, vol, n))
    return out


def nifty_mkt(dates: np.ndarray, cl: np.ndarray) -> c.Mkt:
    empty = (dates, cl * np.nan, cl * np.nan)
    return c.assemble("nifty", (dates, cl.copy(), cl.copy()), set(), (dates - 1, cl, cl), empty, empty)


def panel(seed: int = 5, n: int = N, after: int | None = None) -> r6.Panel:
    """A synthetic panel; with `after`, every price after that day is redrawn."""
    rng = np.random.default_rng(seed)
    dates = weekdays(date(2012, 1, 2), n)
    names = [k for k in r6.TICKERS6 if k != "usdinr"]
    closes = {k: walk(rng, n) for k in names}
    nifty, usd = walk(rng, n, 8000), walk(rng, n, 70, 0.004)
    if after is not None:
        other = np.random.default_rng(seed + 100)
        for k in names:
            closes[k][after + 1 :] = walk(other, n - after - 1)
        nifty[after + 1 :] = walk(other, n - after - 1, 8000)
        usd[after + 1 :] = walk(other, n - after - 1, 70, 0.004)
    raw = {k: (dates, v) for k, v in closes.items()}
    return r6.make_panel(nifty_mkt(dates, nifty), raw, (dates, usd))


def test_fill_forward_stops_after_five_days() -> None:
    x = np.array([1.0, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, 2.0])
    out = r6.fill_forward(x)
    assert np.all(out[1:6] == 1.0)
    assert np.isnan(out[6])
    assert out[7] == 2.0


def test_data_error_day_is_zero() -> None:
    r = r6.day_returns(np.array([100.0, 101.0, 150.0, 151.0]))
    assert np.isnan(r[0])
    assert r[2] == 0.0
    assert r[1] == pytest.approx(0.01)


def test_rupee_rate_is_strictly_earlier() -> None:
    out = r6.earlier(np.array([20200102, 20200103]), np.array([20200102, 20200103]), np.array([70.0, 71.0]))
    assert np.isnan(out[0])
    assert out[1] == 70.0


def test_cash_costs() -> None:
    buy, sell = r6.cash_costs("it")
    fees = (0.0000297 + 1e-6) * 1.18
    assert buy == pytest.approx(0.001 + 0.00015 + fees + 0.0005)
    assert sell == pytest.approx(0.001 + fees + 0.0005)
    assert r6.cash_costs("mid50")[0] == pytest.approx(buy + 0.0005)
    assert r6.cash_costs("it", 2.0)[1] == pytest.approx(2 * sell)


def test_holding_starts_two_days_after_the_signal() -> None:
    p = panel()
    w = {"it": np.r_[np.full(10, np.nan), np.ones(N - 10)]}
    out = r6.book6(p, w)
    assert np.all(np.isnan(out[:12]))
    hedged = p.ret["it"] - p.nifty_ret
    buy, _ = r6.cash_costs("it")
    _, fsell = c.side_costs("nifty")
    assert out[12] == pytest.approx(hedged[12] - buy - fsell)
    day = next(t for t in range(13, 40) if t not in set(p.nifty.expiry))
    assert out[day] == pytest.approx(hedged[day])


def test_hedge_rolls_at_expiry() -> None:
    p = panel()
    w = {"it": np.r_[np.full(10, np.nan), np.ones(N - 10)]}
    out = r6.book6(p, w)
    e = int(p.nifty.expiry[p.nifty.expiry > 20][0])
    fbuy, fsell = c.side_costs("nifty")
    assert out[e] == pytest.approx(p.ret["it"][e] - p.nifty_ret[e] - fbuy - fsell)


def test_switching_sectors_pays_cash_costs_but_not_the_hedge() -> None:
    p = panel()
    w = {"it": np.r_[np.nan, np.ones(29), np.zeros(N - 30)], "bank": np.r_[np.nan, np.zeros(29), np.ones(N - 30)]}
    out = r6.book6(p, w)
    t = 31  # the switch chosen at close 30 is made at close 31
    buy, sell = r6.cash_costs("it")
    gross = p.ret["it"][t] - p.nifty_ret[t]
    roll = sum(c.side_costs("nifty")) if t in set(p.nifty.expiry) else 0.0
    assert out[t] == pytest.approx(gross - buy - sell - roll)


def test_pick_top_needs_every_sector() -> None:
    score = {k: float(i) for i, k in enumerate(r6.SECTORS)}
    assert r6.pick_top(score, 2) == {"psubank": 0.5, "energy": 0.5}
    assert r6.pick_top(score, 2, low=True) == {"it": 0.5, "bank": 0.5}
    score["it"] = np.nan
    assert r6.pick_top(score, 2) is None


def test_psu_momentum_holds_the_stronger_bank_index() -> None:
    p = panel()
    w = r6.psu_vs_private(p, {"n": 20, "mode": "momentum"})
    t = int(c.week_ends(p.dates)[10])
    a = p.close["psubank"][t] / p.close["psubank"][t - 20]
    b = p.close["bank"][t] / p.close["bank"][t - 20]
    assert w["psubank"][t] == (1.0 if a > b else 0.0)
    assert w["bank"][t] == (0.0 if a > b else 1.0)


def test_every_idea_has_a_full_signal_somewhere() -> None:
    p = panel()
    for name, idea in r6.IDEAS6.items():
        for q in idea.grid:
            assert np.isfinite(r6.daily(p, idea, q)).sum() > 100, (name, q)


@pytest.mark.parametrize("name", list(r6.IDEAS6))
def test_no_look_ahead(name: str) -> None:
    t = 1000
    base, moved = panel(), panel(after=t)
    idea = r6.IDEAS6[name]
    for q in idea.grid:
        a, b = r6.daily(base, idea, q), r6.daily(moved, idea, q)
        np.testing.assert_array_equal(a[: t + 1], b[: t + 1], err_msg=f"{name} {q}")
        assert not np.array_equal(a[t + 3 :], b[t + 3 :], equal_nan=True) or np.all(np.isnan(a[t + 3 :]))
