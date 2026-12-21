"""Round 215: timing the Nifty with the copper-to-gold ratio (docs/round215_plan.md), idea 305.

At each month's last NSE trading day, copper's close over gold's (the latest US closes before it) against the same
ratio three months earlier. Long the Nifty future after it rose; otherwise flat or short. Traded at the next close
(METHOD rule 1).

Usage: python r215.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build, parse_ohlc
from r138 import daily, monthly, positions

OUT215 = ROOT / "results" / "round215"
N_TESTS215 = 305  # 304 tests to round 214, 1 idea here
ALPHA215 = 0.05 / N_TESTS215
FIT215 = (200901, 202012)
TEST215 = (202101, 202611)
LAG = 3
DATA215 = ROOT / "data" / "metal215"
MAX_GAP = 7
MAX_SKIP = 0.10
GRID215 = [{"low": "flat"}, {"low": "short"}]


def gap_days(a: int, b: int) -> int:
    """Calendar days from yyyymmdd a to yyyymmdd b."""
    da = date(a // 10000, a // 100 % 100, a % 100)
    db = date(b // 10000, b // 100 % 100, b % 100)
    return (db - da).days


def load_series(name: str) -> tuple[np.ndarray, np.ndarray]:
    """(US session dates, closes) from Yahoo's chart response for HG=F or GC=F."""
    dates, _, close = parse_ohlc(json.loads((DATA215 / f"{name}.json").read_text()))
    return dates, close


def latest_before(d: np.ndarray, c: np.ndarray, t: int) -> float:
    ok = np.isfinite(c)
    d, c = d[ok], c[ok]
    k = int(np.searchsorted(d, t, side="left")) - 1
    return float(c[k]) if k >= 0 and gap_days(int(d[k]), t) <= MAX_GAP else math.nan


def monthly_ratio() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last NSE trading day t, copper over gold at the latest closes before t)."""
    cd, cc = load_series("HG")
    gd, gc = load_series("GC")
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        t = int(nd[mo == m][-1])
        out[int(m)] = (t, latest_before(cd, cc, t) / latest_before(gd, gc, t))
    return out


def readings215(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 risk-on / -1 risk-off / NaN): the ratio against its value LAG months before."""
    out: list[tuple[int, float]] = []
    ms = sorted(vals)
    for k, m in enumerate(ms):
        d, v = vals[m]
        old = vals[ms[k - LAG]][1] if k >= LAG else math.nan
        out.append((d, math.nan if not (math.isfinite(v) and math.isfinite(old)) else (1.0 if v > old else -1.0)))
    return out


def main(stage: str) -> None:
    OUT215.mkdir(parents=True, exist_ok=True)
    reads = readings215(monthly_ratio())
    if stage == "check":
        fit = [s for d, s in reads if FIT215[0] <= d // 100 <= FIT215[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "risk_on_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT215 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT215 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT215[0] <= d // 100 <= FIT215[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID215:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT215)
            _, xm = monthly(dates, mk, *FIT215)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT215 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT215 / "fit.json", {"grid": rows})
        save(OUT215 / "frozen.json", {"copper_gold": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT215 / "frozen.json").read_text())["copper_gold"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST215)
            _, xm = monthly(dates, mk, *TEST215)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA215),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT215 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
