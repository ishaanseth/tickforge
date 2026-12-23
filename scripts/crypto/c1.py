"""Crypto round C1: four trend filters on Bitcoin, long or in cash (docs/crypto/C1_plan.md).

The crypto search is separate from the India search: its own numbering, its own count of ideas and its own bar
(docs/crypto/METHOD.md).
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))
from pit import judge  # noqa: E402
from r3common import monthly, qualifies, summarise  # noqa: E402

DATA = ROOT / "data" / "crypto"
OUT = ROOT / "results" / "crypto" / "C1"
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={now}&interval=1d"
FIT = (20150101, 20201231)
TEST = (20210101, 20261130)
SIDE = 0.003  # 0.25% exchange fee + 0.05% slippage, each buy and each sale
TAX = 0.30
TDS = 0.01
IDEAS = ("mom20", "sma50", "sma200", "cross50_200")
CRYPTO_N = 4  # crypto ideas so far (C1's four)


def download(ticker: str = "BTC-USD", data_dir: Path = DATA) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    url = CHART_URL.format(t=urllib.parse.quote(ticker), now=int(time.time()))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
        (data_dir / f"{ticker}.json").write_bytes(resp.read())


def closes(ticker: str = "BTC-USD", data_dir: Path = DATA) -> tuple[np.ndarray, np.ndarray]:
    """(YYYYMMDD in UTC, close) with days lacking a close dropped."""
    res = json.loads((data_dir / f"{ticker}.json").read_text())["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    d, c = [], []
    for t, x in zip(res["timestamp"], q["close"], strict=True):
        if x is None:
            continue
        u = datetime.fromtimestamp(int(t), tz=timezone.utc)
        d.append(u.year * 10000 + u.month * 100 + u.day)
        c.append(float(x))
    dd = np.array(d, dtype=np.int64)
    _, keep = np.unique(dd, return_index=True)
    return dd[keep], np.array(c)[keep]


def sma(c: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(c), np.nan)
    cs = np.cumsum(np.insert(c, 0, 0.0))
    out[n - 1 :] = (cs[n:] - cs[:-n]) / n
    return out


def signal(c: np.ndarray, idea: str) -> np.ndarray:
    """1 to hold Bitcoin, 0 for cash, NaN before the filter can be computed; from closes up to that day only."""
    with np.errstate(invalid="ignore"):
        if idea == "mom20":
            s = np.full(len(c), np.nan)
            s[20:] = (c[20:] > c[:-20]).astype(float)
            return s
        if idea == "sma50":
            m = sma(c, 50)
            return np.where(np.isfinite(m), (c > m).astype(float), np.nan)
        if idea == "sma200":
            m = sma(c, 200)
            return np.where(np.isfinite(m), (c > m).astype(float), np.nan)
        if idea == "cross50_200":
            a, b = sma(c, 50), sma(c, 200)
            return np.where(np.isfinite(b), (a > b).astype(float), np.nan)
    raise ValueError(idea)


def position(sig: np.ndarray) -> np.ndarray:
    """Holding over day t (close t-1 to close t): rule 1 moves at the close of t+1 on the signal of t, so the
    holding over day t is the signal of t-2."""
    pos = np.zeros(len(sig))
    pos[2:] = np.nan_to_num(sig[:-2])
    return pos


def daily(c: np.ndarray, pos: np.ndarray, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    r = np.zeros(len(c))
    r[1:] = c[1:] / c[:-1] - 1.0
    out = pos * r
    if not gross:
        change = np.abs(np.diff(np.insert(pos, 0, 0.0)))
        # a change at the close of day t is paid on day t's return (it happens at that close)
        cost = np.zeros(len(c))
        cost[:-1] = change[1:] * SIDE * scale
        out = out - cost
    return np.asarray(out, dtype=np.float64)


def after_tax(dates: np.ndarray, c: np.ndarray, pos: np.ndarray, lo: int, hi: int, recover_tds: bool) -> np.ndarray:
    """Monthly returns of an account that pays 30% on each round trip's gain (no loss relief) and 1% TDS on each sale.

    Wealth starts at 1 at the start of the window. A round trip buys at a close and sells at a later close, both with
    trading costs. TDS is withheld from each sale and, if recovered, returned at the end of the calendar year as a
    credit against the tax (only up to the year's tax is set off; the rest is refunded then too)."""
    sel = np.where((dates >= lo) & (dates <= hi))[0]
    w = np.empty(len(sel))
    cash, units, cost_basis = 1.0, 0.0, 0.0
    withheld, year = 0.0, dates[sel[0]] // 10000
    # position held over day t means bought at close t-1
    for j, i in enumerate(sel):
        y = dates[i] // 10000
        if y != year:
            if recover_tds:
                cash += withheld
            withheld, year = 0.0, y
        want = pos[i + 1] if i + 1 < len(pos) else 0.0  # holding over day i+1 is set at the close of day i
        if want > 0 and units == 0.0:
            units = cash * (1 - SIDE) / c[i]
            cost_basis, cash = cash, 0.0
        elif want == 0 and units > 0.0:
            sale = units * c[i]
            net = sale * (1 - SIDE)
            gain = net - cost_basis
            tds = TDS * sale
            tax = TAX * max(gain, 0.0)
            cash = net - tax - tds
            withheld += tds
            units, cost_basis = 0.0, 0.0
        w[j] = cash + units * c[i] * (1 - SIDE) if units else cash
    if recover_tds:
        w[-1] += withheld
    d = dates[sel]
    prev = np.concatenate([[1.0], w[:-1]])
    return monthly(d, w / prev - 1.0, lo, hi)[1]


def run() -> None:
    dates, c = closes()
    OUT.mkdir(parents=True, exist_ok=True)
    day = timedelta(days=1)
    cal = np.array([int((datetime(2015, 1, 1) + day * k).strftime("%Y%m%d")) for k in range(2192)])
    have = np.isin(cal, dates).mean()
    check = {"share_of_days_with_close": float(have), "passes": bool(have >= 0.99)}
    (OUT / "data_check.json").write_text(json.dumps(check, indent=1))
    print("data check", check)
    if not check["passes"]:
        return
    fit: dict[str, Any] = {}
    hold = np.ones(len(c))
    m, bh = monthly(dates, daily(c, hold, gross=True), *FIT)
    fit["buy_and_hold"] = summarise(m, bh)
    for idea in IDEAS:
        pos = position(signal(c, idea))
        m, r = monthly(dates, daily(c, pos), *FIT)
        _, g = monthly(dates, daily(c, pos, gross=True), *FIT)
        s = summarise(m, r)
        fit[idea] = {**s, "before_costs": summarise(m, g), "qualifies": qualifies(s),
                     "after_tax_tds_recovered": summarise(m, after_tax(dates, c, pos, *FIT, True)),
                     "after_tax_tds_lost": summarise(m, after_tax(dates, c, pos, *FIT, False))}  # fmt: skip
        print(idea, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}", fit[idea]["qualifies"])
    (OUT / "fit.json").write_text(json.dumps(fit, indent=1))


def test() -> None:
    dates, c = closes()
    fit = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    out: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    m, bh = monthly(dates, daily(c, np.ones(len(c)), gross=True), *TEST)
    out["buy_and_hold"] = summarise(m, bh)
    for idea in IDEAS:
        if not fit[idea]["qualifies"]:
            continue
        pos = position(signal(c, idea))
        m, r = monthly(dates, daily(c, pos), *TEST)
        _, r15 = monthly(dates, daily(c, pos, scale=1.5), *TEST)
        _, g = monthly(dates, daily(c, pos, gross=True), *TEST)
        out[idea] = {**judge(m, r, r15, bar), "before_costs": summarise(m, g),
                     "after_tax_tds_recovered": summarise(m, after_tax(dates, c, pos, *TEST, True)),
                     "after_tax_tds_lost": summarise(m, after_tax(dates, c, pos, *TEST, False))}  # fmt: skip
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        one = {**out[idea], "bar": bar, "idea": idea, "monthly": series}
        (OUT / f"test_{idea}.json").write_text(json.dumps(one, indent=1))
        o = out[idea]
        print(
            idea,
            f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f} boot {o['p_bootstrap']:.4f}",
            o["checks"],
            o["passes"],
        )
    (OUT / "test.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"download": download, "fit": run, "test": test}[sys.argv[1]]()
