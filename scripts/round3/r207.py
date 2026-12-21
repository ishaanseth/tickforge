"""Round 207: timing the Nifty with the rupee's last month (docs/round207_plan.md), idea 297.

From NSDL's daily pages, RBI's rupee reference rate. Long the Nifty future while the rupee's firming over the last
month is above the median of the previous 24 months; otherwise flat or short. Read at a month's last close, traded at
the next close (METHOD rule 1).

Usage: python r207.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import re
import sys
from itertools import pairwise
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions
from r183 import DATA183, MONTHS

OUT207 = ROOT / "results" / "round207"
N_TESTS207 = 297  # 296 tests to round 206, 1 idea here
ALPHA207 = 0.05 / N_TESTS207
FIT207 = (201201, 202012)
TEST207 = (202101, 202611)
HISTORY, MIN_HISTORY = 24, 20
RATE = re.compile(r"(\d{2})-([A-Z][a-z]{2})-(\d{4}) Equity Stock Exchange (?:\S+ ){4}Rs\.([\d.]+)")
MAX_SKIP = 0.10
GRID207 = [{"low": "flat"}, {"low": "short"}]


def readings207(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 firm / -1 soft / NaN) per month; firm is above the last HISTORY months' median."""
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


def parse_rates(text: str) -> dict[int, float]:
    """Reporting date (yyyymmdd) -> rupees per dollar quoted on NSDL's page."""
    t = re.sub(r"<script.*?</script>", " ", text, flags=re.DOTALL)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " "))
    return {int(m.group(3)) * 10000 + MONTHS[m.group(2)] * 100 + int(m.group(1)): float(m.group(4))
            for m in RATE.finditer(t)}  # fmt: skip


def usable_rates() -> tuple[np.ndarray, np.ndarray]:
    """(day from which each rate is usable: the next reporting date, rate)."""
    rates: dict[int, float] = {}
    for p in sorted(DATA183.glob("2*.html")):
        rates.update(parse_rates(p.read_text(errors="replace")))
    days = sorted(rates)
    return np.array(days[1:]), np.array([rates[d] for d in days[:-1]])


def monthly_rupee() -> dict[int, tuple[int, float]]:
    """yyyymm -> (the month's last NSE trading day t, minus the change in rupees per dollar over the month to t)."""
    ud, ur = usable_rates()
    nd = build("nifty").dates
    mo = nd // 100
    ends = [int(nd[mo == m][-1]) for m in np.unique(mo).tolist()]
    out = {}
    for prev, t in pairwise(ends):
        a = int(np.searchsorted(ud, prev, side="right")) - 1
        b = int(np.searchsorted(ud, t, side="right")) - 1
        out[t // 100] = (t, -(float(ur[b]) - float(ur[a])) if a >= 0 and b > a else math.nan)
    return out


def main(stage: str) -> None:
    OUT207.mkdir(parents=True, exist_ok=True)
    reads = readings207(monthly_rupee())
    if stage == "check":
        fit = [s for d, s in reads if FIT207[0] <= d // 100 <= FIT207[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "firm_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT207 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT207 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT207[0] <= d // 100 <= FIT207[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID207:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT207)
            _, xm = monthly(dates, mk, *FIT207)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT207 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT207 / "fit.json", {"grid": rows})
        save(OUT207 / "frozen.json", {"rupee": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT207 / "frozen.json").read_text())["rupee"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST207)
            _, xm = monthly(dates, mk, *TEST207)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA207),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT207 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
