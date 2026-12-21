"""Round 180: timing the Nifty with its overnight returns (docs/round180_plan.md), idea 270.

Each calendar month from 2011, the sum of the Nifty's close-to-open log returns (after Aboody, Even-Tov, Lehavy and
Trueman 2018). Long the Nifty future while the month's sum is below the median of earlier months; otherwise flat or
short. Read at a month's last close, traded at the next close (METHOD rule 1).

Usage: python r180.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build, read
from r138 import daily, monthly, positions, readings

OUT180 = ROOT / "results" / "round180"
N_TESTS180 = 270  # 269 tests to round 179, 1 idea here
ALPHA180 = 0.05 / N_TESTS180
FIT180 = (201301, 202012)
TEST180 = (202101, 202611)
FIRST_MONTH, MIN_DAYS = 201101, 15
MAX_SKIP = 0.10
GRID180 = [{"low": "flat"}, {"low": "short"}]


def overnight_sum(opens: np.ndarray, prev_closes: np.ndarray) -> float:
    """Sum of ln(open / previous close) over the month's days with both; minus it, so that low overnight reads high."""
    ok = np.isfinite(opens) & np.isfinite(prev_closes) & (opens > 0) & (prev_closes > 0)
    if ok.sum() < MIN_DAYS:
        return math.nan
    return -float(np.log(opens[ok] / prev_closes[ok]).sum())


def monthly_overnight() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last Nifty trading day, minus the month's overnight sum)."""
    d, o, c = read("nifty")
    prev = np.r_[np.nan, c[:-1]]
    mo = d // 100
    out = {}
    for m in np.unique(mo).tolist():
        if m < FIRST_MONTH:
            continue
        k = mo == m
        out[int(m)] = (int(d[k][-1]), overnight_sum(o[k], prev[k]))
    return out


def main(stage: str) -> None:
    OUT180.mkdir(parents=True, exist_ok=True)
    reads = readings(monthly_overnight())
    if stage == "check":
        fit = [s for d, s in reads if FIT180[0] <= d // 100 <= FIT180[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT180 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT180 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT180[0] <= d // 100 <= FIT180[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID180:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT180)
            _, xm = monthly(dates, mk, *FIT180)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT180 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT180 / "fit.json", {"grid": rows})
        save(OUT180 / "frozen.json", {"overnight": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT180 / "frozen.json").read_text())["overnight"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST180)
            _, xm = monthly(dates, mk, *TEST180)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA180),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT180 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
