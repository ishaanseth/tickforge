"""Round 48: pairs trading in stock futures (docs/round48_plan.md), idea 112.

Gatev, Goetzmann and Rouwenhorst's distance method on the shares that have a stock future. Each month end, the n
pairs whose scaled total return indices stayed closest over the last 250 trading days are formed; over the next 126
trading days a pair opens (buy the lower, sell the higher) the day after its gap passes 2 formation standard
deviations and closes the day after the two cross. Six monthly portfolios run at once. Returns are the shares',
costs round 10's stock futures costs, including a roll at each expiry while a pair is open.

Usage: python r48.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import r8
import r10
import r35
from r3common import ROOT, monthly, qualifies, save, summarise
from r8 import Panel, Signals, beyond8
from r9 import DATA9

OUT48 = ROOT / "results" / "round48"
N_TESTS48 = 112  # 111 tests in rounds 1 to 47 and the fund test, 1 idea here
ALPHA48 = 0.05 / N_TESTS48
FORM = 250
MIN_PRICED = 0.95
TRADE = 126
PORTFOLIOS = 6
OPEN_SD = 2.0
GRID48 = [{"n": 10}, {"n": 20}]
FIRST_FORM = 20160531
FIT48 = (20161101, 20201231)
TEST48 = 20210101
CHECK_LAST_FORM = 20200630
MIN_SHARES = 100
MIN_TRADES = 100


@dataclass
class Pair:
    a: int  # panel column
    b: int
    sd: float  # standard deviation of the scaled gap over the formation window


@dataclass
class Trade:
    a: int
    b: int
    sign: float  # +1: a sold and b bought (a was higher); -1: the other way
    open_: int  # day index of the opening close
    close: int  # day index of the closing close


def form(p: Panel, s: Signals, fut: np.ndarray, t: int, n: int) -> tuple[list[Pair], int]:
    """The n closest pairs formed at day t, and how many shares were eligible."""
    hv = np.flatnonzero(p.have[: t + 1])
    if len(hv) < FORM or hv[-1] != t:
        return [], 0
    start = int(hv[-FORM])
    priced = s.nprice[t + 1] - s.nprice[start]
    cols = np.flatnonzero(fut[t] & s.shares & (priced >= MIN_PRICED * FORM))
    if len(cols) < 2:
        return [], len(cols)
    days = hv[-FORM:]
    x = s.index[np.ix_(days, cols)] / s.index[start, cols]
    sq = (x * x).sum(axis=0)
    dist = sq[:, None] + sq[None, :] - 2.0 * (x.T @ x)
    iu = np.triu_indices(len(cols), 1)
    d = dist[iu]
    order = np.lexsort((iu[1], iu[0], d))[:n]
    out = []
    for k in order:
        i, j = int(iu[0][k]), int(iu[1][k])
        out.append(Pair(int(cols[i]), int(cols[j]), float(np.std(x[:, i] - x[:, j], ddof=1))))
    return out, len(cols)


def trade_pair(s: Signals, fut: np.ndarray, pair: Pair, t: int, days: np.ndarray) -> list[Trade]:
    """Open and close a pair over the trading days after formation day t."""
    ga = s.index[days, pair.a] / s.index[t, pair.a]
    gb = s.index[days, pair.b] / s.index[t, pair.b]
    gap = ga - gb
    out: list[Trade] = []
    sign, opened = 0.0, -1
    last = len(days) - 1
    for k in range(len(days)):
        here = int(days[k])
        ok_next = k < last and bool(fut[int(days[k + 1]), pair.a] and fut[int(days[k + 1]), pair.b])
        if sign:
            crossed = np.sign(gap[k]) != sign
            if k == last or not ok_next:
                out.append(Trade(pair.a, pair.b, sign, opened, here))
                sign = 0.0
            elif crossed:
                out.append(Trade(pair.a, pair.b, sign, opened, int(days[k + 1])))
                sign = 0.0
        elif ok_next and abs(gap[k]) > OPEN_SD * pair.sd and k + 1 < last:
            sign, opened = float(np.sign(gap[k])), int(days[k + 1])
    return out


def fut_matrix(p: Panel, c: r10.Ctx10, cols: dict[tuple[int, str], int]) -> np.ndarray:
    """(day, column) True where the share has a stock future that day; days without an F&O file copy the last."""
    pos = {int(d): i for i, d in enumerate(c.days.tolist())}
    out = np.zeros((len(p.dates), len(p.isin)), bool)
    prev = np.zeros(len(p.isin), bool)
    for i, d in enumerate(p.dates.tolist()):
        k = pos.get(int(d))
        if k is not None:
            prev = np.zeros(len(p.isin), bool)
            for sym in c.fut[k]:
                j = cols.get((int(d), sym), -1)
                if j >= 0:
                    prev[j] = True
        out[i] = prev
    return out


def formation_days(p: Panel, s: Signals) -> list[int]:
    return [int(t) for t in s.me if p.dates[t] >= FIRST_FORM]


def all_trades(p: Panel, s: Signals, fut: np.ndarray, n: int) -> list[Trade]:
    out: list[Trade] = []
    hv = np.flatnonzero(p.have)
    for t in formation_days(p, s):
        k = int(np.searchsorted(hv, t))
        days = hv[k + 1 : k + 1 + TRADE]
        if len(days) < 2:
            continue
        pairs, _ = form(p, s, fut, t, n)
        for pr in pairs:
            out.extend(trade_pair(s, fut, pr, t, days))
    return out


def book48(p: Panel, trades: list[Trade], n: int) -> np.ndarray:
    """Daily return on capital: each pair has 1 / (PORTFOLIOS n) of capital on each leg."""
    w = 1.0 / (PORTFOLIOS * n)
    side = r10.side_cost10(p.cost_scale)  # buying and selling one rupee of a future
    ret = np.nan_to_num(p.ret.astype(np.float64))
    out = np.zeros(len(p.dates))
    expiry = np.zeros(len(p.dates), bool)
    expiry[p.expiry] = True
    for tr in trades:
        span = slice(tr.open_ + 1, tr.close + 1)
        out[span] += w * tr.sign * (ret[span, tr.b] - ret[span, tr.a])
        out[tr.open_] -= w * side  # half a round trip on each of two legs
        out[tr.close] -= w * side
        for e in np.flatnonzero(expiry[tr.open_ + 1 : tr.close]) + tr.open_ + 1:
            out[e] -= w * 2.0 * side  # both legs closed and reopened in the next month's contract
    out[~p.have] = np.nan
    return out


def stats(p: Panel, r: np.ndarray, lo: int, hi: int, beta: float | None = None) -> tuple[dict[str, Any], float]:
    months, x, b = beyond8(p, r, lo, hi, beta)
    return summarise(months, x), b


def check48(p: Panel, s: Signals, fut: np.ndarray) -> dict[str, Any]:
    ts = [t for t in formation_days(p, s) if p.dates[t] <= CHECK_LAST_FORM]
    counts = [form(p, s, fut, t, 1)[1] for t in ts]
    share = sum(1 for k in counts if k >= MIN_SHARES) / max(len(counts), 1)
    trades = all_trades(p, s, fut, 20)
    opened = sum(1 for tr in trades if FIT48[0] <= p.dates[tr.open_] <= FIT48[1])
    return {"formations": len(ts), "median_shares": float(np.median(counts)), "min_shares": int(min(counts)),
            "share_100_or_more": share, "trades_opened_fit_n20": opened,
            "passes_plan_check": bool(share >= 0.9 and opened >= MIN_TRADES)}  # fmt: skip


def setup() -> tuple[Panel, Signals, np.ndarray]:
    p = r8.load()
    s = r8.signals(p)
    c = r10.load10()
    need = {int(d): set(c.fut[k]) for k, d in enumerate(c.days.tolist())}
    cols = r35.columns(p, need, DATA9 / "cols48.pkl")
    return p, s, fut_matrix(p, c, cols)


def fit48(p: Panel, s: Signals, fut: np.ndarray) -> dict[str, Any]:
    rows = []
    for q in GRID48:
        trades = all_trades(p, s, fut, q["n"])
        st, b = stats(p, book48(p, trades, q["n"]), *FIT48)
        fit_trades = [tr for tr in trades if FIT48[0] <= p.dates[tr.open_] <= FIT48[1]]
        days = [tr.close - tr.open_ for tr in fit_trades]
        rows.append({**q, **st, "beta": b, "trades": len(fit_trades), "median_days_open": float(np.median(days)),
                     "qualifies": qualifies(st)})  # fmt: skip
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "pairs", "fit": list(FIT48), "grid": rows, "qualifying": len(good), "frozen": frozen}


def passes48(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA48)


def test48(rule: dict[str, Any], p: Panel, s: Signals, fut: np.ndarray) -> dict[str, Any]:
    n = int(rule["n"])
    trades = all_trades(p, s, fut, n)
    hi = int(p.dates[-1])
    main, _ = stats(p, book48(p, trades, n), TEST48, hi, rule["beta"])
    p2 = replace(p, cost_scale=2.0)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": stats(p2, book48(p2, trades, n), TEST48, hi, rule["beta"])[0],
        "2021_2023": stats(p, book48(p, trades, n), TEST48, 20231231, rule["beta"])[0],
        "2024_on": stats(p, book48(p, trades, n), 20240101, hi, rule["beta"])[0],
    }
    _, raw = monthly(p.dates, book48(p, trades, n), TEST48, hi)
    return {"idea": "pairs", "rule": {"n": n}, "beta": rule["beta"], "test": [TEST48, hi], **main,
            "raw_ann_return": float(raw.mean() * 12), "bar": ALPHA48, "passes": passes48(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT48.mkdir(parents=True, exist_ok=True)
    p, s, fut = setup()
    if stage == "check":
        out = check48(p, s, fut)
        save(OUT48 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT48 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        res = fit48(p, s, fut)
        save(OUT48 / "pairs_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"n": fz["n"], "params": ["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                          "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT48 / "frozen.json", {"pairs": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"], r["trades"],
                  r["median_days_open"], r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years before costs, a description only
        p0 = replace(p, cost_scale=0.0)
        rows = []
        for q in GRID48:
            st, _ = stats(p0, book48(p0, all_trades(p0, s, fut, q["n"]), q["n"]), *FIT48)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"]})
        save(OUT48 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT48 / "frozen.json").read_text())["pairs"]
        if rule is None:
            print("nothing frozen")
            return
        res = test48(rule, p, s, fut)
        save(OUT48 / "pairs_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
