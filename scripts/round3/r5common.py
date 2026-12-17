"""Shared pieces of round 5 (see docs/round5_plan.md): Indian index futures from Yahoo Finance's daily prices.

Nifty 50 (and Nifty Bank for one idea) are traded as futures: the index stands in for the
futures price, a long pays a carry per calendar day held across a close, and every trade
pays today's Indian charges. Sensex is used for a pre-sample check, India VIX and the
S&P 500 only as signals.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, excess_over_market, monthly, qualifies, save, summarise

DATA5 = ROOT / "data" / "india"
OUT5 = ROOT / "results" / "round5"
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={now}&interval=1d"
TICKERS = {"nifty": "^NSEI", "bank": "^NSEBANK", "sensex": "^BSESN", "vix": "^INDIAVIX", "spx": "^GSPC"}

FIT5 = (20070917, 20161231)
PRE5 = (19970701, 20070914)
TEST_START5 = 20170101
LAST_DAY5 = 20261216  # data downloaded on 17 Dec 2026 before India's close, so that day's bar is partial
N_TESTS5 = 33  # 19 tests in rounds 1 to 4 and the fund test, 14 ideas here
ALPHA5 = 0.05 / N_TESTS5

CARRY = 0.05  # cash rate less dividend yield, a year, paid by a long per calendar day held over a close
MAX_DAY_MOVE = 0.20
MIN_OPEN_SHARE = 0.80
VOL_TARGET = 0.10
CAP = 2.0

# Per rupee traded: Zerodha's F&O futures charges, December 2026.
STT_SELL = 0.0005
STAMP_BUY = 0.00002
NSE_TXN = 0.0000183
SEBI = 10 / 1e7
BROKERAGE = 20 / 1e6  # Rs 20 an order on Rs 10 lakh
GST = 0.18
SLIP = {"nifty": 0.0001, "bank": 0.00015, "sensex": 0.0001}


def side_costs(leg: str, scale: float = 1.0) -> tuple[float, float]:
    """(cost per rupee bought, cost per rupee sold), each times scale."""
    fees = (NSE_TXN + SEBI + BROKERAGE) * (1 + GST)
    return scale * (STAMP_BUY + fees + SLIP[leg]), scale * (STT_SELL + fees + SLIP[leg])


# ------------------------------------------------------------------ reading Yahoo


def parse_ohlc(obj: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(YYYYMMDD in the exchange's time zone, open, close) from a Yahoo chart response; days without a close dropped."""
    res = obj["chart"]["result"][0]
    off = int(res["meta"].get("gmtoffset", 0))
    q = res["indicators"]["quote"][0]
    dates, op, cl = [], [], []
    for t, o, c in zip(res["timestamp"], q["open"], q["close"], strict=True):
        if c is None:
            continue
        d = datetime.fromtimestamp(int(t) + off, tz=timezone.utc)
        dates.append(d.year * 10000 + d.month * 100 + d.day)
        op.append(np.nan if o is None else float(o))
        cl.append(float(c))
    dd = np.array(dates, dtype=np.int64)
    _, keep = np.unique(dd, return_index=True)
    return dd[keep], np.array(op)[keep], np.array(cl)[keep]


def read(name: str, data_dir: Path = DATA5) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    path = data_dir / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"missing {path}: run `make data-india`")
    d, o, cl = parse_ohlc(json.loads(path.read_text()))
    keep = d <= LAST_DAY5
    return d[keep], o[keep], cl[keep]


def md5s5(data_dir: Path = DATA5) -> dict[str, str]:
    return {f"{n}.json": hashlib.md5((data_dir / f"{n}.json").read_bytes()).hexdigest() for n in TICKERS}  # noqa: S324


# ------------------------------------------------------------------ calendar


def to_date(d: int) -> date:
    return date(d // 10000, d // 100 % 100, d % 100)


def to_int(d: date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def holidays(*calendars: np.ndarray) -> set[int]:
    """Weekdays between the first and last trading day that are missing from every calendar given."""
    traded = set().union(*(set(c.tolist()) for c in calendars))
    lo, hi = min(traded), max(traded)
    out, d = set(), to_date(lo)
    while d <= to_date(hi):
        k = to_int(d)
        if d.weekday() < 5 and k not in traded:
            out.add(k)
        d += timedelta(days=1)
    return out


def days_to_holiday(dates: np.ndarray, hol: set[int]) -> np.ndarray:
    """0 on the last trading day before a holiday, 1 on the day before that, and so on; large if none ahead."""
    pre = np.zeros(len(dates), dtype=bool)
    for i, d in enumerate(dates):
        nxt = to_date(int(d)) + timedelta(days=1)
        while nxt.weekday() >= 5:
            nxt += timedelta(days=1)
        pre[i] = to_int(nxt) in hol
    out = np.full(len(dates), 10**6)
    k = 10**6
    for i in range(len(dates) - 1, -1, -1):
        k = 0 if pre[i] else k + 1
        out[i] = k
    return out


def expiry_days(dates: np.ndarray) -> np.ndarray:
    """Index of each month's F&O expiry: last Thursday to Aug 2025, last Tuesday after; earlier day if shut."""
    out = []
    months = np.unique(dates // 100)
    for ym in months:
        y, m = int(ym // 100), int(ym % 100)
        wd = 3 if ym <= 202508 else 1
        last = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
        while last.weekday() != wd:
            last -= timedelta(days=1)
        if to_int(last) > dates[-1]:
            continue  # the data ends before this month's expiry
        idx = int(np.searchsorted(dates, to_int(last), side="right")) - 1
        if idx >= 0 and dates[idx] // 100 == ym:
            out.append(idx)
    return np.array(out, dtype=np.int64)


def week_ends(dates: np.ndarray) -> np.ndarray:
    """Index of the last trading day of each Monday-to-Sunday week."""
    wk = np.array([to_date(int(d)).isocalendar()[:2] for d in dates])
    key = wk[:, 0] * 100 + wk[:, 1]
    out: np.ndarray = np.flatnonzero(np.r_[key[1:] != key[:-1], True])
    return out


# ------------------------------------------------------------------ the market


@dataclass
class Mkt:
    name: str  # "nifty" or "sensex": the traded index
    dates: np.ndarray
    close: np.ndarray
    rc: np.ndarray  # close to close; NaN on day 0 and on data errors
    ro: np.ndarray  # previous close to open; NaN without a valid open
    ri: np.ndarray  # open to close; NaN without a valid open
    caldays: np.ndarray  # calendar days since the previous trading day
    to_holiday: np.ndarray
    expiry: np.ndarray  # indices of expiry days (empty for sensex)
    us_ret: np.ndarray  # S&P 500's last session before this day
    us_sd: np.ndarray  # standard deviation of the 63 S&P sessions before that one
    vix: np.ndarray  # India VIX close, NaN if absent
    bank_rc: np.ndarray  # Nifty Bank close to close, NaN if absent
    carry: float = CARRY
    cost_scale: float = 1.0

    @property
    def valid_open(self) -> np.ndarray:
        out: np.ndarray = np.isfinite(self.ro)
        return out


def returns(op: np.ndarray, cl: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    prev = np.r_[np.nan, cl[:-1]]
    rc = cl / prev - 1.0
    rc[np.abs(rc) > MAX_DAY_MOVE] = np.nan
    ok = np.isfinite(op) & (op > 0) & np.isfinite(prev) & (op != prev) & (np.abs(op / prev - 1.0) <= MAX_DAY_MOVE)
    ok &= np.isfinite(rc)
    ro = np.where(ok, op / prev - 1.0, np.nan)
    ri = np.where(ok, cl / np.where(ok, op, 1.0) - 1.0, np.nan)
    return rc, ro, ri


def align(dates: np.ndarray, d: np.ndarray, v: np.ndarray) -> np.ndarray:
    """v on the days in `dates` that `d` also has; NaN elsewhere."""
    out = np.full(len(dates), np.nan)
    idx = np.searchsorted(d, dates)
    ok = (idx < len(d)) & (d[np.minimum(idx, len(d) - 1)] == dates)
    out[ok] = v[idx[ok]]
    return out


def us_signal(dates: np.ndarray, ud: np.ndarray, uc: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each day, the S&P 500 return of its last session on an earlier date, and the sd of the 63 before it."""
    ur = np.r_[np.nan, uc[1:] / uc[:-1] - 1.0]
    sd = np.full(len(ur), np.nan)
    for j in range(64, len(ur)):
        sd[j] = np.std(ur[j - 63 : j], ddof=1)
    last = np.searchsorted(ud, dates, side="left") - 1  # last US date strictly before
    ok = last >= 0
    ret, s = np.full(len(dates), np.nan), np.full(len(dates), np.nan)
    ret[ok], s[ok] = ur[last[ok]], sd[last[ok]]
    return ret, s


Series = tuple[np.ndarray, np.ndarray, np.ndarray]  # dates, open, close


def assemble(name: str, traded: Series, hol: set[int], spx: Series, vix: Series, bank: Series) -> Mkt:
    dates, op, cl = traded
    rc, ro, ri = returns(op, cl)
    cal = np.r_[np.nan, [(to_date(int(b)) - to_date(int(a))).days for a, b in pairwise(dates)]]
    us_ret, us_sd = us_signal(dates, spx[0], spx[2])
    bd, bo, bc = bank
    brc = align(dates, bd, returns(bo, bc)[0])
    brc[~np.isfinite(np.r_[np.nan, align(dates, bd, bc)[:-1]])] = np.nan  # needs Bank's close the day before too
    return Mkt(
        name=name,
        dates=dates,
        close=cl,
        rc=rc,
        ro=ro,
        ri=ri,
        caldays=cal,
        to_holiday=days_to_holiday(dates, hol),
        expiry=expiry_days(dates) if name == "nifty" else np.array([], dtype=np.int64),
        us_ret=us_ret,
        us_sd=us_sd,
        vix=align(dates, vix[0], vix[2]),
        bank_rc=brc,
    )


def build(name: str, data_dir: Path = DATA5) -> Mkt:
    nifty, sensex = read("nifty", data_dir), read("sensex", data_dir)
    hol = holidays(nifty[0], sensex[0])
    traded = nifty if name == "nifty" else sensex
    return assemble(name, traded, hol, read("spx", data_dir), read("vix", data_dir), read("bank", data_dir))


# ------------------------------------------------------------------ trading


def book(m: Mkt, w_on: np.ndarray, w_in: np.ndarray, leg: str = "", rc: np.ndarray | None = None) -> np.ndarray:
    """Daily net return of holding w_on from the previous close to the open and w_in from the open to the close.

    NaN positions mean the rule has not started: those days are NaN. Where w_on == w_in the day's
    close-to-close return is used. A day without a valid open, on which the two differ, is spent flat.
    Each change in position pays the buy or sell cost on the day it happens; a position held over a
    close pays (or, short, earns) the carry for the calendar days to the next trading day.
    """
    leg = leg or m.name
    rc = m.rc if rc is None else rc
    started = np.isfinite(w_on) & np.isfinite(w_in)
    a, b = np.nan_to_num(w_on), np.nan_to_num(w_in)
    a[0] = 0.0
    split = a != b
    bad = split & ~m.valid_open
    a[bad], b[bad] = 0.0, 0.0
    split &= ~bad
    gross = np.where(split, a * np.nan_to_num(m.ro) + b * np.nan_to_num(m.ri), a * np.nan_to_num(rc))
    carry = m.carry * a * np.nan_to_num(m.caldays) / 365.0
    buy, sell = side_costs(leg, m.cost_scale)

    def cost(d: np.ndarray) -> np.ndarray:
        out: np.ndarray = buy * np.maximum(d, 0.0) + sell * np.maximum(-d, 0.0)
        return out

    at_open = cost(b - a)
    at_close = cost(np.r_[a[1:], a[-1] if len(a) else 0.0] - b)
    at_close[-1] = 0.0
    out: np.ndarray = gross - carry - at_open - at_close
    entry = np.flatnonzero(~started[:-1] & started[1:])
    out[entry + 1] -= at_close[entry]  # the trade into the first position is charged on its first day
    out[~started] = np.nan
    return out


def close_to_close(m: Mkt, w: np.ndarray, leg: str = "", rc: np.ndarray | None = None) -> np.ndarray:
    """w[t] is held from close t-1 to close t."""
    return book(m, w, w, leg, rc)


def from_close(pos: np.ndarray) -> np.ndarray:
    """A position chosen at close t is held over day t + 1."""
    out: np.ndarray = np.r_[np.nan, pos[:-1]]
    return out


def hold_between(m: Mkt, rebal: np.ndarray, size: np.ndarray) -> np.ndarray:
    """Position chosen at each rebal close, held from the next day to the next rebalance; NaN before the first."""
    pos = np.full(len(m.dates), np.nan)
    for k, d in enumerate(rebal):
        end = rebal[k + 1] + 1 if k + 1 < len(rebal) else len(pos)
        pos[d + 1 : end] = size[k]
    return pos


def vol_scale(past: np.ndarray) -> float:
    past = past[np.isfinite(past)]
    vol = float(np.std(past, ddof=1) * np.sqrt(252)) if len(past) > 20 else 0.0
    return min(VOL_TARGET / vol, CAP) if vol > 0 else 0.0


def market(m: Mkt) -> np.ndarray:
    """Daily excess return of a long futures position held all the time, before trading costs."""
    out: np.ndarray = m.rc - m.carry * m.caldays / 365.0
    return out


# ------------------------------------------------------------------ fit and test

Evaluate5 = Callable[[Mkt, Point], np.ndarray]


@dataclass
class Idea:
    grid: list[Point]
    evaluate: Evaluate5
    pre_sample: bool  # can run on Sensex 1997-2007
    uses_open: bool


def beyond_market(
    m: Mkt, daily: np.ndarray, lo: int, hi: int, beta: float | None = None
) -> tuple[np.ndarray, np.ndarray, float]:
    months, r = monthly(m.dates, daily, lo, hi)
    _, mk = monthly(m.dates, np.where(np.isfinite(daily), market(m), np.nan), lo, hi)
    x, b = excess_over_market(months, r, mk, beta)
    return months, x, b


def open_share(m: Mkt, lo: int, hi: int) -> float:
    sel = (m.dates >= lo) & (m.dates <= hi)
    return float(m.valid_open[sel].mean()) if sel.any() else 0.0


def passes5(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA5)


def fit_idea(name: str, idea: Idea, nifty: Mkt, sensex: Mkt) -> dict[str, Any]:
    share = open_share(nifty, *FIT5)
    if idea.uses_open and share < MIN_OPEN_SHARE:
        return {"idea": name, "dropped": f"valid opens on {share:.0%} of fit days", "frozen": None, "grid": []}
    pre_ok = idea.pre_sample and (not idea.uses_open or open_share(sensex, *PRE5) >= MIN_OPEN_SHARE)
    rows = []
    for p in idea.grid:
        months, x, b = beyond_market(nifty, idea.evaluate(nifty, p), *FIT5)
        s = summarise(months, x)
        row: dict[str, Any] = {**p, **s, "beta": b}
        ok = qualifies(s)
        if pre_ok:
            _, px, pb = beyond_market(sensex, idea.evaluate(sensex, p), *PRE5)
            row["pre_sample"] = {"months": len(px), "ann_return": float(px.mean() * 12), "beta": pb}
            ok = ok and bool(px.mean() > 0)
        row["qualifies"] = ok
        rows.append(row)
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {
        "idea": name,
        "fit": list(FIT5),
        "pre_sample_window": list(PRE5) if pre_ok else None,
        "valid_open_share_fit": share,
        "grid_points": len(rows),
        "qualifying": len(good),
        "frozen": frozen,
        "grid": rows,
    }


def test_idea(name: str, idea: Idea, rule: dict[str, Any], nifty: Mkt) -> dict[str, Any]:
    p = {k: rule[k] for k in rule["params"]}
    hi = int(nifty.dates[-1])

    def run(m: Mkt, lo: int = TEST_START5, top: int = hi) -> dict[str, Any]:
        months, x, _ = beyond_market(m, idea.evaluate(m, p), lo, top, rule["beta"])
        return {**summarise(months, x), "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]}

    main = run(nifty)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(nifty, cost_scale=2.0)),
        "carry_3pct": run(replace(nifty, carry=0.03)),
        "carry_7pct": run(replace(nifty, carry=0.07)),
        "2017_2021": run(nifty, TEST_START5, 20211231),
        "2022_on": run(nifty, 20220101, hi),
    }
    return {
        "idea": name,
        "rule": p,
        "beta": rule["beta"],
        "test": [TEST_START5, hi],
        **main,
        "bar": ALPHA5,
        "passes": passes5(main),
        "checks": {k: {q: v[q] for q in keep} for k, v in checks.items()},
    }


def download(data_dir: Path = DATA5) -> None:
    import urllib.parse
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    for name, t in TICKERS.items():
        url = CHART_URL.format(t=urllib.parse.quote(t), now=now)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            (data_dir / f"{name}.json").write_bytes(resp.read())
        print("downloaded", name, t)
    save(OUT5 / "source_md5.json", md5s5(data_dir))


if __name__ == "__main__":
    download()
