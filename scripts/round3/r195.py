"""Round 195: the Supertrend rule on Nifty futures (docs/round195_plan.md), idea 285.

Supertrend (10-day ATR, multiple 3) on the Nifty's daily high, low and close; long the Nifty future while the trend is
up, flat or short while down; the trend at a close is traded at the next close (METHOD rule 1).

Usage: python r195.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT195 = ROOT / "results" / "round195"
N_TESTS195 = 285  # 284 tests to round 194, 1 idea here
ALPHA195 = 0.05 / N_TESTS195
FIT195 = (200801, 202012)
TEST195 = (202101, 202611)
ATR_DAYS, MULT = 10, 3.0
DATA195 = ROOT / "data" / "india" / "nifty.json"
MAX_SKIP = 0.10
GRID195 = [{"low": "flat"}, {"low": "short"}]


def load_hlc() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(dates, high, low, close) from the Yahoo chart file, in the exchange's time zone."""
    res = json.loads(DATA195.read_text())["chart"]["result"][0]
    off = int(res["meta"].get("gmtoffset", 0))
    q = res["indicators"]["quote"][0]
    rows = {}
    for t, hi, lo, cl in zip(res["timestamp"], q["high"], q["low"], q["close"], strict=True):
        d = datetime.fromtimestamp(int(t) + off, tz=timezone.utc)
        bad = hi is None or lo is None or cl is None or hi <= lo
        rows[d.year * 10000 + d.month * 100 + d.day] = (math.nan, math.nan, math.nan) if bad else (hi, lo, cl)
    days = np.array(sorted(rows))
    v = np.array([rows[k] for k in days], dtype=float)
    return days, v[:, 0], v[:, 1], v[:, 2]


def supertrend(hi: np.ndarray, lo: np.ndarray, cl: np.ndarray, n: int = ATR_DAYS, mult: float = MULT) -> np.ndarray:
    """+1 up / -1 down / NaN before the ATR exists, at each day's close; bad days carry the last state."""
    out = np.full(len(cl), np.nan)
    atr = math.nan
    trs: list[float] = []
    prev_close = math.nan
    fu = fl = math.nan
    trend = math.nan
    for i in range(len(cl)):
        if not (math.isfinite(hi[i]) and math.isfinite(lo[i]) and math.isfinite(cl[i])):
            out[i] = trend
            continue
        tr = hi[i] - lo[i] if not math.isfinite(prev_close) else max(hi[i] - lo[i], abs(hi[i] - prev_close),
                                                                      abs(lo[i] - prev_close))  # fmt: skip
        if math.isnan(atr):
            trs.append(tr)
            if len(trs) == n:
                atr = float(np.mean(trs))
        else:
            atr = (atr * (n - 1) + tr) / n
        if math.isfinite(atr):
            mid = (hi[i] + lo[i]) / 2.0
            bu, bl = mid + mult * atr, mid - mult * atr
            fu = bu if math.isnan(fu) or bu < fu or prev_close > fu else fu
            fl = bl if math.isnan(fl) or bl > fl or prev_close < fl else fl
            if math.isnan(trend):
                trend = 1.0 if cl[i] > mid else -1.0
            elif trend < 0 and cl[i] > fu:
                trend = 1.0
            elif trend > 0 and cl[i] < fl:
                trend = -1.0
        out[i] = trend
        prev_close = cl[i]
    return out


def readings195() -> list[tuple[int, float]]:
    """(yyyymmdd, trend) for every day of the Yahoo file."""
    days, hi, lo, cl = load_hlc()
    tr = supertrend(hi, lo, cl)
    return [(int(d), float(v)) for d, v in zip(days, tr, strict=True)]


def main(stage: str) -> None:
    OUT195.mkdir(parents=True, exist_ok=True)
    reads = readings195()
    if stage == "check":
        fit = [s for d, s in reads if FIT195[0] <= d // 100 <= FIT195[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_days": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.95}  # fmt: skip
        save(OUT195 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT195 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT195[0] <= d // 100 <= FIT195[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID195:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT195)
            _, xm = monthly(dates, mk, *FIT195)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT195 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT195 / "fit.json", {"grid": rows})
        save(OUT195 / "frozen.json", {"supertrend": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT195 / "frozen.json").read_text())["supertrend"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST195)
            _, xm = monthly(dates, mk, *TEST195)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA195),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT195 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
