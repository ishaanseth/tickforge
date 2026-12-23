"""Crypto round C3: volatility-managed Bitcoin, Bitcoin-Ether rotation, weekdays only (docs/crypto/C3_plan.md)."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c2
import numpy as np

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C3"
IDEAS = ("volmanaged", "rotation", "weekdays")
FITS = {"volmanaged": c1.FIT, "rotation": (20180101, 20201231), "weekdays": c1.FIT}
CRYPTO_N = 12
TARGET = 0.60
BAND = 0.1


def panel() -> tuple[np.ndarray, np.ndarray]:
    """Days on which both coins close (from Ether's first day), and closes (days, [btc, eth])."""
    db, cb = c1.closes("BTC-USD")
    de, ce = c1.closes("ETH-USD")
    days = np.intersect1d(db, de)
    return days, np.column_stack([cb[np.isin(db, days)], ce[np.isin(de, days)]])


def weights(idea: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(days, closes [n, k], weight held over each day [n, k]); weights over day t are set from closes to t-2."""
    if idea in ("volmanaged", "weekdays"):
        d, c = c1.closes("BTC-USD")
        n = len(d)
        w = np.zeros(n)
        if idea == "weekdays":
            w = 1.0 - c2.holding(d, c, "weekend")
        else:
            r = np.zeros(n)
            r[1:] = np.log(c[1:] / c[:-1])
            want = np.full(n, np.nan)
            for t in range(30, n):
                vol = r[t - 29 : t + 1].std(ddof=1) * np.sqrt(365)
                want[t] = min(1.0, TARGET / vol) if vol > 0 else 1.0
            held, cur = np.zeros(n), 0.0
            for t in range(2, n):
                x = want[t - 2]
                if np.isfinite(x) and abs(x - cur) > BAND:
                    cur = x
                held[t] = cur
            w = held
        return d, c[:, None], w[:, None]
    if idea == "rotation":
        d, c = panel()
        n = len(d)
        days = [c2.to_date(int(x)) for x in d]
        w = np.zeros((n, 2))
        pick: int | None = None
        for t in range(n):
            # signal at Sunday's close t-1 -> traded at Monday's close t -> held from day t+1
            if t >= 31 and days[t - 1].weekday() == 6:
                past = c[t - 1] / c[t - 31]
                pick = int(np.argmax(past))
            if pick is not None and t + 1 < n:
                w[t + 1, pick] = 1.0
        return d, c, w
    raise ValueError(idea)


def daily(c: np.ndarray, w: np.ndarray, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    r = np.zeros_like(c)
    r[1:] = c[1:] / c[:-1] - 1.0
    out = (w * r).sum(axis=1)
    if not gross:
        change = np.abs(np.diff(np.vstack([np.zeros((1, c.shape[1])), w]), axis=0)).sum(axis=1)
        cost = np.zeros(len(c))
        cost[:-1] = change[1:] * c1.SIDE * scale  # paid at the close where the weight changes
        out = out - cost
    return np.asarray(out, dtype=np.float64)


def after_tax(d: np.ndarray, c: np.ndarray, w: np.ndarray, lo: int, hi: int, recover_tds: bool) -> np.ndarray:
    """Monthly returns after 30% on each sale's gain (average cost, no loss relief) and 1% TDS on each sale."""
    sel = np.where((d >= lo) & (d <= hi))[0]
    k = c.shape[1]
    cash, units, basis = 1.0, np.zeros(k), np.zeros(k)
    withheld, year = 0.0, d[sel[0]] // 10000
    wealth = np.empty(len(sel))
    for j, i in enumerate(sel):
        if d[i] // 10000 != year:
            if recover_tds:
                cash += withheld
            withheld, year = 0.0, d[i] // 10000
        target = w[i + 1] if i + 1 < len(w) else np.zeros(k)
        value = units * c[i]
        total = cash + value.sum()
        for a in range(k):  # sales first
            want = target[a] * total
            if value[a] > want + 1e-12 and units[a] > 0:
                frac = (value[a] - want) / value[a]
                sale = value[a] * frac
                net = sale * (1 - c1.SIDE)
                gain = net - basis[a] * frac
                cash += net - c1.TAX * max(gain, 0.0) - c1.TDS * sale
                withheld += c1.TDS * sale
                units[a] *= 1 - frac
                basis[a] *= 1 - frac
        value = units * c[i]
        total = cash + value.sum()
        for a in range(k):  # then purchases
            want = min(target[a] * total, cash)
            if want > value[a] + 1e-12 and (want - value[a]) > 1e-9:
                spend = min(want - value[a], cash)
                units[a] += spend * (1 - c1.SIDE) / c[i, a]
                basis[a] += spend
                cash -= spend
        wealth[j] = cash + (units * c[i]).sum() * (1 - c1.SIDE)
    if recover_tds:
        wealth[-1] += withheld
    prev = np.concatenate([[1.0], wealth[:-1]])
    return np.asarray(monthly(d[sel], wealth / prev - 1.0, lo, hi)[1], dtype=np.float64)


def describe(d: np.ndarray, c: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, g = monthly(d, daily(c, w, gross=True), lo, hi)
    _, bh = monthly(d, daily(c[:, :1], np.ones((len(d), 1)), gross=True), lo, hi)
    return {"before_costs": summarise(m, g), "bitcoin_buy_and_hold": summarise(m, bh),
            "after_tax_tds_recovered": summarise(m, after_tax(d, c, w, lo, hi, True)),
            "after_tax_tds_lost": summarise(m, after_tax(d, c, w, lo, hi, False))}  # fmt: skip


def fit() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    out: dict[str, Any] = {}
    for idea in IDEAS:
        d, c, w = weights(idea)
        lo, hi = FITS[idea]
        m, r = monthly(d, daily(c, w), lo, hi)
        s = summarise(m, r)
        out[idea] = {**s, **describe(d, c, w, lo, hi), "qualifies": qualifies(s), "fit_years": [lo, hi]}
        o = out[idea]
        print(
            idea,
            f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}",
            f"gross {o['before_costs']['ann_return']:.3f} bh {o['bitcoin_buy_and_hold']['ann_return']:.3f}",
            o["qualifies"],
        )
    (OUT / "fit.json").write_text(json.dumps(out, indent=1))


def test() -> None:
    f = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    out: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    for idea in IDEAS:
        if not f[idea]["qualifies"]:
            continue
        d, c, w = weights(idea)
        m, r = monthly(d, daily(c, w), *c1.TEST)
        _, r15 = monthly(d, daily(c, w, scale=1.5), *c1.TEST)
        out[idea] = {**judge(m, r, r15, bar), **describe(d, c, w, *c1.TEST)}
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        (OUT / f"test_{idea}.json").write_text(json.dumps({**out[idea], "idea": idea, "monthly": series}, indent=1))
        o = out[idea]
        print(idea, f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"fit": fit, "test": test}[sys.argv[1]]()
