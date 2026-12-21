"""Round 165: timing the Nifty with policy uncertainty in the news (docs/round165_plan.md), idea 255.

Each calendar month, the share of GDELT's India articles carrying Baker, Bloom and Davis's economy, policy and
uncertainty themes together (after Brogaard and Detzel 2015). Long the Nifty future while the month's share is above
the median of earlier months; otherwise flat or short. Read at a month's last close, traded at the next close (METHOD
rule 1). Data: the GDELT Project.

Usage: python r165.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT165 = ROOT / "results" / "round165"
N_TESTS165 = 255  # 254 tests to round 164, 1 idea here
ALPHA165 = 0.05 / N_TESTS165
FIT165 = (201701, 202012)
TEST165 = (202101, 202611)
DATA165 = ROOT / "data" / "gdelt165" / "epu.tsv"
FIRST_TAGGED, MIN_ARTICLES, MIN_HISTORY = 201601, 10_000, 12
MAX_SKIP = 0.10
GRID165 = [{"low": "flat"}, {"low": "short"}]


def load_counts() -> dict[int, tuple[int, int]]:
    """UTC day -> (India articles, India articles with all three EPU themes)."""
    out = {}
    for line in DATA165.read_text().splitlines()[1:]:
        d, n, e = line.split("\t")
        out[int(d)] = (int(n), int(e))
    return out


def epu_share(counts: dict[int, tuple[int, int]], month: int, last_day: int) -> float:
    """The month's EPU share over UTC days from its first day to the day before last_day; NaN when untagged or thin."""
    if month < FIRST_TAGGED:
        return math.nan
    n = e = 0
    for d, (a, b) in counts.items():
        if d // 100 == month and d < last_day:
            n, e = n + a, e + b
    return e / n if n >= MIN_ARTICLES else math.nan


def readings165(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 above / -1 at or below / NaN) per month, against the median of all earlier readings."""
    out: list[tuple[int, float]] = []
    past: list[float] = []
    for m in sorted(vals):
        d, v = vals[m]
        if math.isfinite(v) and len(past) >= MIN_HISTORY:
            out.append((d, 1.0 if v > float(np.median(past)) else -1.0))
        else:
            out.append((d, math.nan))
        if math.isfinite(v):
            past.append(v)
    return out


def monthly_epu() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last Nifty trading day, the month's EPU share)."""
    counts = load_counts()
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        if m < 201502:
            continue
        day = int(nd[mo == m][-1])
        out[int(m)] = (day, epu_share(counts, int(m), day))
    return out


def main(stage: str) -> None:
    OUT165.mkdir(parents=True, exist_ok=True)
    reads = readings165(monthly_epu())
    if stage == "check":
        fit = [s for d, s in reads if FIT165[0] <= d // 100 <= FIT165[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT165 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT165 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT165[0] <= d // 100 <= FIT165[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID165:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT165)
            _, xm = monthly(dates, mk, *FIT165)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT165 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT165 / "fit.json", {"grid": rows})
        save(OUT165 / "frozen.json", {"epu": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT165 / "frozen.json").read_text())["epu"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST165)
            _, xm = monthly(dates, mk, *TEST165)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA165),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT165 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
