"""Round 211: timing the Nifty with the tone of all quarterly-results news (docs/round211_plan.md), idea 301.

At each month's last NSE trading day, the article-weighted mean GDELT tone of all companies' quarterly-results news on
whole UTC days 1 to 90 before. Long the Nifty future after months when that tone is at or below the median of the
previous 12 months; otherwise flat or short (after Kothari, Lewellen and Warner 2006). Traded at the next close (METHOD
rule 1). Data: the GDELT Project.

Usage: python r211.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date, timedelta
from typing import Any

import numpy as np
import r144
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT211 = ROOT / "results" / "round211"
DATA211T = ROOT / "data" / "gdelt211" / "market_test.tsv"
N_TESTS211 = 301  # 300 tests to round 210, 1 idea here
ALPHA211 = 0.05 / N_TESTS211
FIT211 = (201707, 202012)
TEST211 = (202101, 202611)
WINDOW, MIN_ARTICLES = 90, 100
HISTORY, MIN_HISTORY = 12, 10
MAX_SKIP = 0.10
GRID211 = [{"low": "flat"}, {"low": "short"}]


def market_tone(tone: r144.Tone, day: int) -> float:
    """Article-weighted mean tone of every symbol's results articles on whole UTC days 1 to WINDOW before day."""
    d0 = date(day // 10000, day // 100 % 100, day % 100)
    lo = int((d0 - timedelta(days=WINDOW)).strftime("%Y%m%d"))
    n, s = 0, 0.0
    for rows in tone.values():
        for d, c, t in rows:
            if lo <= d < day:
                n += c
                s += c * t
    return s / n if n >= MIN_ARTICLES else math.nan


def readings211(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 weak news / -1 good news / NaN); good is above the previous HISTORY months' median."""
    out: list[tuple[int, float]] = []
    ms = sorted(vals)
    for k, m in enumerate(ms):
        d, v = vals[m]
        past = [vals[x][1] for x in ms[max(0, k - HISTORY) : k] if math.isfinite(vals[x][1])]
        if math.isfinite(v) and len(past) >= MIN_HISTORY:
            out.append((d, -1.0 if v > float(np.median(past)) else 1.0))
        else:
            out.append((d, math.nan))
    return out


def monthly_tone(tone: r144.Tone, market: dict[int, float] | None = None) -> dict[int, tuple[int, float]]:
    """yyyymm -> (month's last NSE trading day t, market tone); `market` gives readings already summed in BigQuery
    (the test years), keyed by t."""
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        if m < 201604:
            continue
        t = int(nd[mo == m][-1])
        out[int(m)] = (t, market[t] if market is not None and t in market else market_tone(tone, t))
    return out


def load_market(lines: list[str]) -> dict[int, float]:
    """t -> article-weighted mean tone, from (t, articles, sum of tones) rows; NaN under MIN_ARTICLES."""
    out = {}
    for line in lines:
        if line.strip():
            t, n, s = line.split("\t")
            out[int(t)] = float(s) / int(n) if int(n) >= MIN_ARTICLES else math.nan
    return out


def load(stage: str) -> dict[int, tuple[int, float]]:
    tone = r144.load_tone(r144.DATA144.read_text().splitlines())
    market = load_market(DATA211T.read_text().splitlines()) if stage == "test" else None
    return monthly_tone(tone, market)


def main(stage: str) -> None:
    OUT211.mkdir(parents=True, exist_ok=True)
    reads = readings211(load(stage))
    if stage == "check":
        fit = [s for d, s in reads if FIT211[0] <= d // 100 <= FIT211[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "weak_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT211 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT211 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT211[0] <= d // 100 <= FIT211[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID211:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT211)
            _, xm = monthly(dates, mk, *FIT211)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT211 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT211 / "fit.json", {"grid": rows})
        save(OUT211 / "frozen.json", {"market_tone": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT211 / "frozen.json").read_text())["market_tone"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST211)
            _, xm = monthly(dates, mk, *TEST211)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA211),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT211 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
