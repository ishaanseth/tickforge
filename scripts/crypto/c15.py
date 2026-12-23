"""Crypto round C15: funding crowding as a crash filter on Bitcoin, long spot or cash (docs/crypto/C15_plan.md)."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c12
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C15"
UM = c1.ROOT / "data" / "crypto" / "binance_um"
FIT = (20200101, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 30
GRID = (80, 90)
WIN, MIN_RATES, LOOK, MIN_HIST = 7, 15, 365, 90
SYM = "BTCUSDT"


def calendar(lo: int, hi: int) -> np.ndarray:
    d = pd.date_range(pd.to_datetime(str(lo)), pd.to_datetime(str(hi)), freq="D")
    return np.array([int(x.strftime("%Y%m%d")) for x in d], dtype=np.int64)


def btc_funding() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(calendar days from the first BTCUSDT settlement's day, known sums, known counts)."""
    z = np.load(UM / "funding.npz")
    m = z["sym"] == SYM
    t = z["time"][m]
    first = pd.Timestamp(int(t.min()), unit="ms", tz="UTC")
    last = pd.Timestamp(int(t.max()), unit="ms", tz="UTC")
    days = calendar(int(first.strftime("%Y%m%d")), int(last.strftime("%Y%m%d")))
    _, known, count = c12.funding_arrays(days, [SYM], z["sym"][m], t, z["rate"][m])
    return days, known[:, 0], count[:, 0]


def mean7(known: np.ndarray, count: np.ndarray) -> np.ndarray:
    """F(t): mean of rates known at day t's close and settled in days t-6..t; NaN with fewer than 15 rates."""
    s = pd.Series(known).rolling(WIN, min_periods=WIN).sum().to_numpy()
    n = pd.Series(count).rolling(WIN, min_periods=WIN).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n >= MIN_RATES, s / n, np.nan)


def threshold(f: np.ndarray, p: float) -> np.ndarray:
    """Q(t): P-th percentile of non-missing F over days t-364..t (all history before 365 days); NaN under 90 values."""
    q = np.full(len(f), np.nan)
    for t in range(len(f)):
        w = f[max(0, t - LOOK + 1) : t + 1]
        w = w[np.isfinite(w)]
        if len(w) >= MIN_HIST:
            q[t] = np.percentile(w, p)
    return q


def fsignal(f: np.ndarray, p: float) -> np.ndarray:
    """1 hold, 0 cash, NaN (cash) when F or Q is missing; from rates known at each close only."""
    q = threshold(f, p)
    with np.errstate(invalid="ignore"):
        return np.where(np.isfinite(f) & np.isfinite(q), (f < q).astype(float), np.nan)


def on_dates(fdays: np.ndarray, sig: np.ndarray, dates: np.ndarray) -> np.ndarray:
    """Signals placed on Yahoo's days by date; NaN for days without a funding signal."""
    row = {int(d): i for i, d in enumerate(fdays)}
    return np.array([sig[row[int(d)]] if int(d) in row else np.nan for d in dates])


def share(days: np.ndarray, have: np.ndarray, lo: int, hi: int) -> float:
    cal = calendar(lo, hi)
    return float(np.isin(cal, days[have]).mean())


def data_check(dates: np.ndarray, fdays: np.ndarray, count: np.ndarray) -> dict[str, Any]:
    have = count > 0
    res = {"first_settlement_day": int(fdays[0]), "fit_share_days_with_funding": share(fdays, have, *FIT),
           "test_share_days_with_funding": share(fdays, have, *TEST),
           "fit_share_days_with_close": share(dates, np.ones(len(dates), bool), *FIT),
           "test_share_days_with_close": share(dates, np.ones(len(dates), bool), *TEST),
           "rates_per_day_median_fit": float(np.median(count[(fdays >= FIT[0]) & (fdays <= FIT[1])]))}  # fmt: skip
    res["passes"] = bool(
        res["fit_share_days_with_funding"] >= 0.99
        and res["fit_share_days_with_close"] >= 0.99
        and res["test_share_days_with_close"] >= 0.99
    )
    return res


def describe(dates: np.ndarray, c: np.ndarray, pos: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, g = monthly(dates, c1.daily(c, pos, gross=True), lo, hi)
    _, bh = monthly(dates, c1.daily(c, np.ones(len(c)), gross=True), lo, hi)
    sel = (dates >= lo) & (dates <= hi)
    entries = np.diff(np.insert(pos, 0, 0.0)) > 0
    years = sel.sum() / 365.25
    return {"before_costs": summarise(m, g), "buy_and_hold": summarise(m, bh),
            "share_days_held": float(pos[sel].mean()), "round_trips_a_year": float(entries[sel].sum() / years),
            "after_tax_tds_recovered": summarise(m, c1.after_tax(dates, c, pos, lo, hi, True)),
            "after_tax_tds_lost": summarise(m, c1.after_tax(dates, c, pos, lo, hi, False))}  # fmt: skip


def run(stage: str) -> None:
    dates, c = c1.closes()
    fdays, known, count = btc_funding()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(dates, fdays, count)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    f = mean7(known, count)
    pos = {f"P{p}": c1.position(on_dates(fdays, fsignal(f, p), dates)) for p in GRID}
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for name, ps in pos.items():
            m, r = monthly(dates, c1.daily(c, ps), *FIT)
            s = summarise(m, r)
            o = out["grid"][name] = {**s, **describe(dates, c, ps, *FIT), "qualifies": qualifies(s)}
            print(name, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} sh {s['sharpe']:.2f} {s['years_up']}/{s['years']}",
                  f"gross {o['before_costs']['ann_return']:.3f} bh {o['buy_and_hold']['ann_return']:.3f}",
                  f"held {o['share_days_held']:.2f} trips {o['round_trips_a_year']:.1f}", o["qualifies"])  # fmt: skip
        ok = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(ok, key=lambda k: out["grid"][k]["sharpe"]) if ok else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    name = json.loads((OUT / "fit.json").read_text())["frozen"]
    if name is None:
        raise SystemExit("nothing qualified on the fit; no test")
    bar = 0.05 / CRYPTO_N
    ps = pos[name]
    m, r = monthly(dates, c1.daily(c, ps), *TEST)
    _, r15 = monthly(dates, c1.daily(c, ps, scale=1.5), *TEST)
    res = {"idea": "funding_filter", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N, "bar": bar,
           **judge(m, r, r15, bar), **describe(dates, c, ps, *TEST)}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_funding_filter.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
