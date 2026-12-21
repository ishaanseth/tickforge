"""Round 176: timing the Nifty with market turnover (docs/round176_plan.md), idea 266.

Each calendar month, the mean daily rupees traded across NSE's EQ shares (Baker and Stein 2004). Long the Nifty future
while the month's turnover is below the median of the previous 24 months; otherwise flat or short. Read at a month's
last close, traded at the next close (METHOD rule 1).

Usage: python r176.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r8
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT176 = ROOT / "results" / "round176"
N_TESTS176 = 266  # 265 tests to round 175, 1 idea here
ALPHA176 = 0.05 / N_TESTS176
FIT176 = (201001, 202012)
TEST176 = (202101, 202611)
MIN_FILE_DAYS, HISTORY, MIN_HISTORY = 15, 24, 20
MAX_SKIP = 0.10
GRID176 = [{"low": "flat"}, {"low": "short"}]


def turnover(value: np.ndarray, eq: np.ndarray) -> float:
    """value, eq: (day, share) rupees traded and EQ flags for one month's file days. Minus the mean daily total."""
    if len(value) < MIN_FILE_DAYS:
        return math.nan
    return -float(np.where(eq, value, 0.0).sum(axis=1).mean())


def readings176(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 above / -1 at or below / NaN) per month, against the previous HISTORY months' median."""
    out: list[tuple[int, float]] = []
    ms = sorted(vals)
    for k, m in enumerate(ms):
        d, v = vals[m]
        past = [vals[x][1] for x in ms[max(0, k - HISTORY) : k] if math.isfinite(vals[x][1])]
        if math.isfinite(v) and len(past) >= MIN_HISTORY:
            out.append((d, 1.0 if v > float(np.median(past)) else -1.0))
        else:
            out.append((d, math.nan))
    return out


def monthly_turnover() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last share-file day, minus the month's mean daily rupees traded)."""
    p = r8.load()
    mo = p.dates // 100
    out = {}
    for m in np.unique(mo).tolist():
        k = (mo == m) & p.have
        if not k.any():
            continue
        out[int(m)] = (int(p.dates[k][-1]), turnover(p.value[k].astype(np.float64), p.eq[k]))
    return out


def main(stage: str) -> None:
    OUT176.mkdir(parents=True, exist_ok=True)
    reads = readings176(monthly_turnover())
    if stage == "check":
        fit = [s for d, s in reads if FIT176[0] <= d // 100 <= FIT176[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT176 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT176 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT176[0] <= d // 100 <= FIT176[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID176:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT176)
            _, xm = monthly(dates, mk, *FIT176)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT176 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT176 / "fit.json", {"grid": rows})
        save(OUT176 / "frozen.json", {"turnover": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT176 / "frozen.json").read_text())["turnover"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST176)
            _, xm = monthly(dates, mk, *TEST176)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA176),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT176 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
