"""Round 231: Wikipedia views of Indian companies before Nifty moves (docs/round231_plan.md), idea 321.

Each week, at its last NSE trading day t, the English Wikipedia views of round 96's F&O company titles summed over
the 7 UTC days before t. Short the Nifty future while that sum is above the mean of the previous dt weeks', long
otherwise (Moat et al. 2013), traded at the next close.

Usage: python r231.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date, timedelta
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT231 = ROOT / "results" / "round231"
WIKI = ROOT / "data" / "wiki"
DATA231T = ROOT / "data" / "wiki231" / "weekly_test.tsv"
N_TESTS231 = 321  # 320 tests to round 230, 1 idea here
ALPHA231 = 0.05 / N_TESTS231
FIT231 = (201606, 202012)
TEST231 = (202101, 202611)
GRID231 = [{"dt": 3}, {"dt": 6}]


def ymd(d: date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def day(x: int) -> date:
    return date(x // 10000, x // 100 % 100, x % 100)


def daily_totals() -> dict[int, int]:
    """UTC day -> views summed over all titles."""
    tot: dict[int, int] = {}
    for f in sorted(WIKI.glob("pageviews_*.tsv")):
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            _, pairs = line.split("\t")
            for p in pairs.split(","):
                d, v = p.split(":")
                tot[int(d)] = tot.get(int(d), 0) + int(v)
    return tot


def week_ends(dates: np.ndarray) -> list[int]:
    """The last NSE trading day of each ISO week."""
    out: dict[tuple[int, int], int] = {}
    for d in dates.tolist():
        out[day(int(d)).isocalendar()[:2]] = int(d)
    return sorted(out.values())


def weekly_views(tot: dict[int, int], ends: list[int]) -> dict[int, float]:
    """t -> views over the 7 UTC days before t; NaN unless all 7 days are present."""
    out = {}
    for t in ends:
        ds = [ymd(day(t) - timedelta(days=k)) for k in range(1, 8)]
        out[t] = float(sum(tot[d] for d in ds)) if all(d in tot for d in ds) else math.nan
    return out


def readings(n: dict[int, float], dt: int) -> list[tuple[int, float]]:
    """(t, -1 views rose: short / +1 long / NaN), rose meaning above the mean of the previous dt readings."""
    ts = sorted(n)
    out: list[tuple[int, float]] = []
    for k, t in enumerate(ts):
        past = [n[x] for x in ts[max(0, k - dt) : k]]
        if k < dt or not math.isfinite(n[t]) or not all(math.isfinite(v) for v in past):
            out.append((t, math.nan))
        else:
            out.append((t, -1.0 if n[t] > float(np.mean(past)) else 1.0))
    return out


def main(stage: str) -> None:
    OUT231.mkdir(parents=True, exist_ok=True)
    m0 = build("nifty")
    ends = week_ends(m0.dates)
    n = weekly_views(daily_totals(), ends)
    if stage == "test":
        for line in DATA231T.read_text().splitlines():
            if line.strip():
                t, v = line.split("\t")
                n[int(t)] = float(v)
    fit_weeks = [t for t in ends if FIT231[0] <= t // 100 <= FIT231[1]]
    if stage == "check":
        share = sum(1 for t in fit_weeks if math.isfinite(n[t])) / len(fit_weeks)
        res: dict[str, Any] = {"fit_weeks": len(fit_weeks), "share_with_reading": share,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT231 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT231 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID231:
            reads = readings(n, g["dt"])
            dates, net, mk = daily(positions(m0.dates, reads, "short"), scale)
            ms, x = monthly(dates, net, *FIT231)
            _, xm = monthly(dates, mk, *FIT231)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            fit_reads = [v for t, v in reads if FIT231[0] <= t // 100 <= FIT231[1] and math.isfinite(v)]
            short_share = sum(1 for v in fit_reads if v < 0) / len(fit_reads)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": beta, "short_share": short_share, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3),
                  round(short_share, 2))  # fmt: skip
        if stage == "gross":
            save(OUT231 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(GRID231, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT231 / "fit.json", {"grid": rows})
        save(OUT231 / "frozen.json", {"wiki_moves": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else best["dt"])
        return
    if stage == "test":
        rule = json.loads((OUT231 / "frozen.json").read_text())["wiki_moves"]
        if rule is None:
            raise SystemExit("nothing frozen")
        dt, beta = int(rule["dt"]), float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5):
            dates, net, mk = daily(positions(m0.dates, readings(n, dt), "short"), scale)
            ms, x = monthly(dates, net, *TEST231)
            _, xm = monthly(dates, mk, *TEST231)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"dt": dt}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA231)}
        save(OUT231 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
