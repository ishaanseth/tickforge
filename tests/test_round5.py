"""Round 5: reading Yahoo's daily bars, the Indian calendar, costs and carry, and no look-ahead for every idea."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common as c  # noqa: E402
import r5ideas  # noqa: E402

IST = 19800


def chart(ts: list[int], op: list[float | None], cl: list[float | None]) -> dict[str, object]:
    quote = {"quote": [{"open": op, "close": cl}]}
    return {"chart": {"result": [{"meta": {"gmtoffset": IST}, "timestamp": ts, "indicators": quote}]}}


def weekdays(start: date, n: int) -> np.ndarray:
    out: list[int] = []
    d = start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(c.to_int(d))
        d += timedelta(days=1)
    return np.array(out, dtype=np.int64)


def synthetic(n: int = 900, seed: int = 3) -> tuple[c.Series, c.Series, c.Series, c.Series]:
    rng = np.random.default_rng(seed)
    dates = weekdays(date(2015, 1, 1), n)
    cl = 8000 * np.cumprod(1 + rng.normal(0.0004, 0.01, n))
    op = cl * (1 + rng.normal(0, 0.003, n))
    op[0] = cl[0] * 1.001
    bc = 18000 * np.cumprod(1 + rng.normal(0.0004, 0.013, n))
    bo = bc * (1 + rng.normal(0, 0.003, n))
    vix = 15 * np.exp(np.cumsum(rng.normal(0, 0.05, n)))
    us_dates = weekdays(date(2014, 12, 1), n + 40)
    us = 2000 * np.cumprod(1 + rng.normal(0.0003, 0.01, len(us_dates)))
    nan = np.full(len(us_dates), np.nan)
    return (dates, op, cl), (dates, bo, bc), (dates, np.full(n, np.nan), vix), (us_dates, nan, us)


def mkt(nifty: c.Series, bank: c.Series, vix: c.Series, spx: c.Series, hol: set[int] | None = None) -> c.Mkt:
    return c.assemble("nifty", nifty, hol or set(), spx, vix, bank)


def test_parse_ohlc_uses_exchange_dates_and_keeps_missing_opens() -> None:
    ts = [1704167100, 1704253500, 1704339900]  # 2, 3, 4 Jan 2024, 09:15 IST
    d, op, cl = c.parse_ohlc(chart(ts, [100.0, None, 102.0], [101.0, 102.0, None]))
    assert d.tolist() == [20240102, 20240103]
    assert op[0] == 100.0
    assert np.isnan(op[1])
    assert cl.tolist() == [101.0, 102.0]


def test_stale_opens_and_huge_moves_are_dropped() -> None:
    cl = np.array([100.0, 101.0, 102.0, 150.0])
    op = np.array([99.0, 100.0, 101.5, 140.0])  # day 1 opens at the previous close: stale
    rc, ro, ri = c.returns(op, cl)
    assert np.isnan(rc[0])
    assert np.isnan(ro[1])
    assert np.isnan(ri[1])
    assert rc[2] == pytest.approx(102 / 101 - 1)
    assert ro[2] == pytest.approx(101.5 / 101 - 1)
    assert np.isnan(rc[3])  # +47% in a day: a data error
    assert np.isnan(ro[3])


def test_holidays_need_both_feeds_and_count_back_from_the_holiday() -> None:
    a = np.array([20240102, 20240103, 20240105, 20240108, 20240110])
    b = np.array([20240102, 20240103, 20240105, 20240108, 20240109, 20240110])
    hol = c.holidays(a, b)
    assert hol == {20240104}  # 9 Jan is in one feed, so it is a gap, not a holiday
    dth = c.days_to_holiday(b, hol)
    assert dth[1] == 0  # 3 Jan is the last day before the 4 Jan holiday
    assert dth[0] == 1
    assert dth[2] > 100


def test_expiry_moves_from_thursday_to_tuesday_and_before_holidays() -> None:
    dates = weekdays(date(2024, 1, 1), 45)
    dates = dates[dates != 20240125]  # last Thursday of Jan 2024 shut
    e = c.expiry_days(dates)
    assert dates[e[0]] == 20240124
    assert dates[e[1]] == 20240229
    late = weekdays(date(2025, 8, 1), 45)
    e2 = c.expiry_days(late)
    assert [int(late[i]) for i in e2] == [20250828, 20250930]


def test_us_signal_uses_only_earlier_us_dates() -> None:
    ud = np.array([20240102, 20240103, 20240104])
    uc = np.array([100.0, 110.0, 99.0])
    ret, _ = c.us_signal(np.array([20240103, 20240104, 20240105]), ud, uc)
    assert np.isnan(ret[0])  # the only earlier US session is the first, with no return
    assert ret[1] == pytest.approx(0.10)
    assert ret[2] == pytest.approx(-0.10)


def test_costs_match_the_plan() -> None:
    buy, sell = c.side_costs("nifty")
    assert buy == pytest.approx(1.66e-4, abs=1e-6)
    assert sell == pytest.approx(6.46e-4, abs=1e-6)
    b2, s2 = c.side_costs("bank", 2.0)
    assert s2 - sell * 2 == pytest.approx(2 * 0.5e-4)
    assert b2 == pytest.approx(2 * (buy + 0.5e-4))


def test_one_long_day_pays_entry_exit_and_carry_and_a_short_earns_carry() -> None:
    nifty, bank, vix, spx = synthetic(40)
    m = mkt(nifty, bank, vix, spx)
    buy, sell = c.side_costs("nifty")
    w = np.zeros(40)
    w[10] = 1.0
    out = c.close_to_close(m, w)
    carry = c.CARRY * m.caldays[10] / 365
    assert out[9] == pytest.approx(-buy)  # bought at the close of day 9
    assert out[10] == pytest.approx(m.rc[10] - carry - sell)
    assert np.count_nonzero(out) == 2
    short = c.close_to_close(m, -w)
    assert short[9] == pytest.approx(-sell)
    assert short[10] == pytest.approx(-m.rc[10] + carry - buy)


def test_intraday_positions_pay_no_carry_and_skip_days_without_an_open() -> None:
    nifty, bank, vix, spx = synthetic(30)
    op = nifty[1].copy()
    op[5] = nifty[2][4]  # stale open on day 5
    m = mkt((nifty[0], op, nifty[2]), bank, vix, spx)
    buy, sell = c.side_costs("nifty")
    w_in = np.ones(30)
    out = c.book(m, np.zeros(30), w_in)
    assert out[5] == 0.0
    assert out[6] == pytest.approx(m.ri[6] - buy - sell)


def test_tuesday_point_holds_from_monday_close_to_tuesday_close() -> None:
    nifty, bank, vix, spx = synthetic(60)
    m = mkt(nifty, bank, vix, spx)
    out = r5ideas.weekday(m, {"day": 1, "sign": 1})
    dow = np.array([c.to_date(int(d)).weekday() for d in m.dates])
    buy, sell = c.side_costs("nifty")
    tue = np.flatnonzero(dow == 1)[1]
    assert out[tue] == pytest.approx(m.rc[tue] - c.CARRY * m.caldays[tue] / 365 - sell)
    assert out[tue - 1] == pytest.approx(-buy)
    assert out[np.flatnonzero(dow == 3)].tolist() == [0.0] * len(np.flatnonzero(dow == 3))


def test_every_grid_has_the_planned_size() -> None:
    sizes = {k: len(v.grid) for k, v in r5ideas.IDEAS.items()}
    assert sizes == {
        "weekday": 10,
        "overnight_intraday": 4,
        "turn_of_month": 6,
        "expiry": 6,
        "pre_holiday": 4,
        "halloween": 2,
        "tsmom": 4,
        "moving_average": 6,
        "big_fall": 6,
        "bank_vs_nifty": 6,
        "vol_managed": 2,
        "follow_us": 4,
        "gaps": 4,
        "high_vix": 4,
    }
    assert pytest.approx(0.05 / 33) == c.ALPHA5


@pytest.mark.parametrize("name", list(r5ideas.IDEAS))
def test_no_look_ahead(name: str) -> None:
    """Changing every price after day t leaves every net return on or before t unchanged."""
    nifty, bank, vix, spx = synthetic()
    t = 700
    hol = {20170704}
    base = mkt(nifty, bank, vix, spx, hol)
    rng = np.random.default_rng(11)

    def bump(s: c.Series) -> c.Series:
        d, o, cl = (x.copy() for x in s)
        f = np.r_[np.ones(t + 1), 1 + rng.normal(0, 0.05, len(d) - t - 1)]
        return d, o * f, cl * f

    later = mkt(bump(nifty), bump(bank), bump(vix), spx, hol)
    idea = r5ideas.IDEAS[name]
    for p in idea.grid:
        a, b = idea.evaluate(base, p), idea.evaluate(later, p)
        np.testing.assert_allclose(b[: t + 1], a[: t + 1], equal_nan=True, err_msg=f"{name} {p}")
        assert np.isfinite(a[t]), f"{name} {p} not started by day {t}"
