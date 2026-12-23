"""Round 216: timing the Nifty with US credit (docs/round216_plan.md), idea 306.

At each month's last NSE trading day, HYG's dividend-adjusted close over IEF's (the latest US closes before it)
against the same ratio three months earlier. Long the Nifty future after it rose; otherwise flat or short. Traded at
the next close (METHOD rule 1).

Usage: python r216.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date, datetime, timezone
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

UTC = timezone.utc  # datetime.UTC needs Python 3.11; the package supports 3.10

OUT216 = ROOT / "results" / "round216"
N_TESTS216 = 306  # 305 tests to round 215, 1 idea here
ALPHA216 = 0.05 / N_TESTS216
FIT216 = (200901, 202012)
TEST216 = (202101, 202611)
LAG = 3
DATA216 = ROOT / "data" / "credit216"
MAX_GAP = 7
MAX_SKIP = 0.10
GRID216 = [{"low": "flat"}, {"low": "short"}]


def gap_days(a: int, b: int) -> int:
    """Calendar days from yyyymmdd a to yyyymmdd b."""
    da = date(a // 10000, a // 100 % 100, a % 100)
    db = date(b // 10000, b // 100 % 100, b % 100)
    return (db - da).days


def load_series(name: str) -> tuple[np.ndarray, np.ndarray]:
    """(US session dates, dividend-adjusted closes) from Yahoo's chart response for HYG or IEF."""
    res = json.loads((DATA216 / f"{name}.json").read_text())["chart"]["result"][0]
    tz = res["meta"]["gmtoffset"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    days, vals = [], []
    for ts, a in zip(res["timestamp"], adj, strict=True):
        if a is None:
            continue
        d = datetime.fromtimestamp(ts + tz, tz=UTC)
        days.append(d.year * 10000 + d.month * 100 + d.day)
        vals.append(float(a))
    return np.array(days, dtype=np.int64), np.array(vals)


def latest_before(d: np.ndarray, c: np.ndarray, t: int) -> float:
    ok = np.isfinite(c)
    d, c = d[ok], c[ok]
    k = int(np.searchsorted(d, t, side="left")) - 1
    return float(c[k]) if k >= 0 and gap_days(int(d[k]), t) <= MAX_GAP else math.nan


def monthly_ratio() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last NSE trading day t, HYG over IEF at the latest closes before t)."""
    cd, cc = load_series("HYG")
    gd, gc = load_series("IEF")
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        t = int(nd[mo == m][-1])
        out[int(m)] = (t, latest_before(cd, cc, t) / latest_before(gd, gc, t))
    return out


def readings216(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 risk-on / -1 risk-off / NaN): the ratio against its value LAG months before."""
    out: list[tuple[int, float]] = []
    ms = sorted(vals)
    for k, m in enumerate(ms):
        d, v = vals[m]
        old = vals[ms[k - LAG]][1] if k >= LAG else math.nan
        out.append((d, math.nan if not (math.isfinite(v) and math.isfinite(old)) else (1.0 if v > old else -1.0)))
    return out


def main(stage: str) -> None:
    OUT216.mkdir(parents=True, exist_ok=True)
    reads = readings216(monthly_ratio())
    if stage == "check":
        fit = [s for d, s in reads if FIT216[0] <= d // 100 <= FIT216[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "risk_on_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT216 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT216 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT216[0] <= d // 100 <= FIT216[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID216:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT216)
            _, xm = monthly(dates, mk, *FIT216)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT216 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT216 / "fit.json", {"grid": rows})
        save(OUT216 / "frozen.json", {"us_credit": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT216 / "frozen.json").read_text())["us_credit"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST216)
            _, xm = monthly(dates, mk, *TEST216)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA216),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT216 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
