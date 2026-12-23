"""Crypto round C2: weekend, big drop, turn of month, halving cycle and RSI 2 on Bitcoin (docs/crypto/C2_plan.md)."""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from typing import Any

import c1
import numpy as np

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C2"
IDEAS = ("weekend", "big_drop", "turn_of_month", "halving", "rsi2")
CRYPTO_N = 9
HALVINGS = (date(2012, 11, 28), date(2016, 7, 9), date(2020, 5, 11), date(2024, 4, 19))


def to_date(d: int) -> date:
    return date(d // 10000, d // 100 % 100, d % 100)


def holding(dates: np.ndarray, c: np.ndarray, idea: str) -> np.ndarray:
    """Holding over each day (close t-1 to close t); 1 or 0. Price signals use closes up to t-2."""
    n = len(dates)
    days = [to_date(int(d)) for d in dates]
    h = np.zeros(n)
    if idea == "weekend":
        h = np.array([1.0 if x.weekday() >= 5 else 0.0 for x in days])
    elif idea == "turn_of_month":
        for i, x in enumerate(days):
            last = (x.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            h[i] = 1.0 if x.day <= 3 or x.day >= last.day - 1 else 0.0
    elif idea == "halving":
        for i, x in enumerate(days):
            h[i] = 1.0 if any(0 < (x - v).days <= 540 for v in HALVINGS) else 0.0
    elif idea == "big_drop":
        r = np.full(n, np.nan)
        r[1:] = c[1:] / c[:-1] - 1.0
        sig = np.zeros(n)
        for t in np.where(r < -0.05)[0]:
            sig[t : t + 5] = 1.0  # signal days t..t+4 => held over days t+2..t+6 (5 days)
        h[2:] = sig[:-2]
    elif idea == "rsi2":
        sig = rsi2_signal(c)
        h[2:] = sig[:-2]
    else:
        raise ValueError(idea)
    return h


def rsi2_signal(c: np.ndarray) -> np.ndarray:
    """In from a close with Wilder 2-day RSI below 10 until a close with RSI above 70."""
    d = np.diff(c)
    up, dn = np.maximum(d, 0.0), np.maximum(-d, 0.0)
    au, ad = up[:2].mean(), dn[:2].mean()
    rsi = np.full(len(c), np.nan)
    for t in range(2, len(d)):
        au, ad = (au + up[t]) / 2.0, (ad + dn[t]) / 2.0
        rsi[t + 1] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
    sig, inside = np.zeros(len(c)), False
    for t in range(len(c)):
        if np.isfinite(rsi[t]):
            if not inside and rsi[t] < 10:
                inside = True
            elif inside and rsi[t] > 70:
                inside = False
        sig[t] = 1.0 if inside else 0.0
    return sig


def describe(dates: np.ndarray, c: np.ndarray, pos: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, g = monthly(dates, c1.daily(c, pos, gross=True), lo, hi)
    return {"before_costs": summarise(m, g), "days_held": float(pos[(dates >= lo) & (dates <= hi)].mean()),
            "after_tax_tds_recovered": summarise(m, c1.after_tax(dates, c, pos, lo, hi, True)),
            "after_tax_tds_lost": summarise(m, c1.after_tax(dates, c, pos, lo, hi, False))}  # fmt: skip


def fit() -> None:
    dates, c = c1.closes()
    OUT.mkdir(parents=True, exist_ok=True)
    out: dict[str, Any] = {}
    for idea in IDEAS:
        pos = holding(dates, c, idea)
        m, r = monthly(dates, c1.daily(c, pos), *c1.FIT)
        s = summarise(m, r)
        out[idea] = {**s, **describe(dates, c, pos, *c1.FIT), "qualifies": qualifies(s)}
        g = out[idea]["before_costs"]
        print(
            idea,
            f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']} gross {g['ann_return']:.3f}",
            f"held {out[idea]['days_held']:.2f}",
            out[idea]["qualifies"],
        )
    (OUT / "fit.json").write_text(json.dumps(out, indent=1))


def test() -> None:
    dates, c = c1.closes()
    f = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    out: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    for idea in IDEAS:
        if not f[idea]["qualifies"]:
            continue
        pos = holding(dates, c, idea)
        m, r = monthly(dates, c1.daily(c, pos), *c1.TEST)
        _, r15 = monthly(dates, c1.daily(c, pos, scale=1.5), *c1.TEST)
        out[idea] = {**judge(m, r, r15, bar), **describe(dates, c, pos, *c1.TEST)}
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        one = {**out[idea], "bar": bar, "idea": idea, "monthly": series}
        (OUT / f"test_{idea}.json").write_text(json.dumps(one, indent=1))
        o = out[idea]
        print(idea, f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"fit": fit, "test": test}[sys.argv[1]]()
