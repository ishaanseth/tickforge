"""Round 178: timing the Nifty with average stock variance (docs/round178_plan.md), idea 267.

Each calendar month, the equal-weighted mean variance of NSE shares' daily returns (Goyal and Santa-Clara 2003). Long
the Nifty future while the latest reading is above the median of earlier months; otherwise flat or short. Read at a
month's last close, traded at the next close (METHOD rule 1).

Usage: python r178.py check | fit | gross | test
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

OUT178 = ROOT / "results" / "round178"
N_TESTS178 = 268  # 267 tests to round 177, 1 idea here
ALPHA178 = 0.05 / N_TESTS178
FIT178 = (201001, 202012)
TEST178 = (202101, 202611)
MIN_DAYS, MAX_ABS, MIN_VALUE, MIN_SHARES = 15, 0.5, 1e6, 500
MAX_SKIP = 0.10
GRID178 = [{"low": "flat"}, {"low": "short"}]


def average_variance(r: np.ndarray, v: np.ndarray) -> float:
    """r, v: (day, share) returns and rupees traded in one month. Equal-weighted mean of qualifying shares' variance."""
    ok = np.isfinite(r)
    days = ok.sum(axis=0)
    big = (np.abs(np.where(ok, r, 0.0)) >= MAX_ABS).any(axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # shares with no day in the month
        med_v = np.nanmedian(np.where(ok, v, np.nan), axis=0)
    keep = (days >= MIN_DAYS) & ~big & (np.nan_to_num(med_v) >= MIN_VALUE)
    var = []
    for j in np.flatnonzero(keep).tolist():
        x = r[ok[:, j], j]
        var.append(float(np.mean((x - x.mean()) ** 2)))
    return float(np.mean(var)) if len(var) >= MIN_SHARES else math.nan


def monthly_variance() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last share-file day, the month's average variance)."""
    p = r8.load()
    mo = p.dates // 100
    out = {}
    for m in np.unique(mo).tolist():
        k = (mo == m) & p.have
        if not k.any():
            continue
        d = average_variance(p.ret[k].astype(np.float64), p.value[k])
        out[int(m)] = (int(p.dates[k][-1]), d)
    return out


def main(stage: str) -> None:
    OUT178.mkdir(parents=True, exist_ok=True)
    reads = readings(monthly_variance())
    if stage == "check":
        fit = [s for d, s in reads if FIT178[0] <= d // 100 <= FIT178[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT178 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT178 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT178[0] <= d // 100 <= FIT178[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID178:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT178)
            _, xm = monthly(dates, mk, *FIT178)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT178 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT178 / "fit.json", {"grid": rows})
        save(OUT178 / "frozen.json", {"variance": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT178 / "frozen.json").read_text())["variance"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST178)
            _, xm = monthly(dates, mk, *TEST178)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA178),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT178 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
