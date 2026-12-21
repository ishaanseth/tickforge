"""Round 177: timing the Nifty with average skewness (docs/round177_plan.md), idea 267.

Each calendar month, the equal-weighted mean skewness of NSE shares' daily returns (Jondeau, Zhang and Zhu 2019). Long
the Nifty future while the latest reading is below the median of earlier months; otherwise flat or short. Read at a
month's last close, traded at the next close (METHOD rule 1).

Usage: python r177.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
import warnings
from typing import Any

import numpy as np
import r8
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions, readings

OUT177 = ROOT / "results" / "round177"
N_TESTS177 = 267  # 266 tests to round 176, 1 idea here
ALPHA177 = 0.05 / N_TESTS177
FIT177 = (201001, 202012)
TEST177 = (202101, 202611)
MIN_DAYS, MAX_ABS, MIN_VALUE, MIN_SHARES = 15, 0.5, 1e6, 500
MAX_SKIP = 0.10
GRID177 = [{"low": "flat"}, {"low": "short"}]


def average_skewness(r: np.ndarray, v: np.ndarray) -> float:
    """r, v: (day, share) returns and rupees traded in one month. Equal-weighted mean of qualifying shares' skewness."""
    ok = np.isfinite(r)
    days = ok.sum(axis=0)
    big = (np.abs(np.where(ok, r, 0.0)) >= MAX_ABS).any(axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # shares with no day in the month
        med_v = np.nanmedian(np.where(ok, v, np.nan), axis=0)
    keep = (days >= MIN_DAYS) & ~big & (np.nan_to_num(med_v) >= MIN_VALUE)
    skews = []
    for j in np.flatnonzero(keep).tolist():
        x = r[ok[:, j], j]
        d = x - x.mean()
        sd = float(np.sqrt(np.mean(d**2)))
        if sd > 0:
            skews.append(float(np.mean(d**3)) / sd**3)
    return float(np.mean(skews)) if len(skews) >= MIN_SHARES else math.nan


def monthly_skewness() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last share-file day, minus the month's average skewness)."""
    p = r8.load()
    mo = p.dates // 100
    out = {}
    for m in np.unique(mo).tolist():
        k = (mo == m) & p.have
        if not k.any():
            continue
        d = average_skewness(p.ret[k].astype(np.float64), p.value[k])
        out[int(m)] = (int(p.dates[k][-1]), -d if math.isfinite(d) else math.nan)
    return out


def main(stage: str) -> None:
    OUT177.mkdir(parents=True, exist_ok=True)
    reads = readings(monthly_skewness())
    if stage == "check":
        fit = [s for d, s in reads if FIT177[0] <= d // 100 <= FIT177[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT177 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT177 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT177[0] <= d // 100 <= FIT177[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID177:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT177)
            _, xm = monthly(dates, mk, *FIT177)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT177 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT177 / "fit.json", {"grid": rows})
        save(OUT177 / "frozen.json", {"skewness": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT177 / "frozen.json").read_text())["skewness"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST177)
            _, xm = monthly(dates, mk, *TEST177)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA177),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT177 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
