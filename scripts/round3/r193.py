"""Round 193: timing the Nifty with fear abroad, the US VIX (docs/round193_plan.md), idea 283.

At each month's last NSE trading day, the VIX close of the latest US session dated before it. Long the Nifty future
while that reading is above the median of the previous 24 months; otherwise flat or short. Traded at the next close
(METHOD rule 1).

Usage: python r193.py check | fit | gross | test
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

OUT193 = ROOT / "results" / "round193"
N_TESTS193 = 283  # 282 tests to round 192, 1 idea here
ALPHA193 = 0.05 / N_TESTS193
FIT193 = (201001, 202012)
TEST193 = (202101, 202611)
HISTORY, MIN_HISTORY = 24, 20
DATA193 = ROOT / "data" / "vix193" / "vix.json"
MAX_GAP = 7
MAX_SKIP = 0.10
GRID193 = [{"low": "flat"}, {"low": "short"}]


def readings193(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 fearful / -1 calm / NaN) per month; fearful is above the previous HISTORY months' median."""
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


def gap_days(a: int, b: int) -> int:
    """Calendar days from yyyymmdd a to yyyymmdd b."""
    da = date(a // 10000, a // 100 % 100, a % 100)
    db = date(b // 10000, b // 100 % 100, b % 100)
    return (db - da).days


def load_vix() -> tuple[np.ndarray, np.ndarray]:
    """(US session dates, VIX closes) from Yahoo's chart response."""
    dates, _, close = parse_ohlc(json.loads(DATA193.read_text()))
    return dates, close


def monthly_vix() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last NSE trading day t, VIX close of the latest US session dated before t)."""
    vd, vc = load_vix()
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        t = int(nd[mo == m][-1])
        k = int(np.searchsorted(vd, t, side="left")) - 1
        out[int(m)] = (t, float(vc[k]) if k >= 0 and gap_days(int(vd[k]), t) <= MAX_GAP else math.nan)
    return out


def main(stage: str) -> None:
    OUT193.mkdir(parents=True, exist_ok=True)
    reads = readings193(monthly_vix())
    if stage == "check":
        fit = [s for d, s in reads if FIT193[0] <= d // 100 <= FIT193[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "fearful_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT193 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT193 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT193[0] <= d // 100 <= FIT193[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID193:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT193)
            _, xm = monthly(dates, mk, *FIT193)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT193 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT193 / "fit.json", {"grid": rows})
        save(OUT193 / "frozen.json", {"us_vix": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT193 / "frozen.json").read_text())["us_vix"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST193)
            _, xm = monthly(dates, mk, *TEST193)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA193),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT193 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
