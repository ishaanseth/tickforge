"""Round 230: timing the Nifty with foreign investors' bond buying (docs/round230_plan.md), idea 320.

At each month's last NSE trading day t, FPIs' net debt investment over the month's NSDL reporting dates before t. Long
the Nifty future while that sum is above the median of the previous 24 months; otherwise flat or short. Traded at the
next close (METHOD rule 1).

Usage: python r230.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import re
import sys
from typing import Any

import numpy as np
import r214
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions
from r183 import DATA183, MONTHS, amount

OUT230 = ROOT / "results" / "round230"
N_TESTS230 = 320  # 319 tests to round 229, 1 idea here
ALPHA230 = 0.05 / N_TESTS230
FIT230 = (201201, 202012)
TEST230 = (202101, 202611)
MAX_SKIP = 0.10
GRID230 = [{"low": "flat"}, {"low": "short"}]
NUM = r"(\(?-?[\d,]+\.\d+\)?)"
DATE = re.compile(r"(\d{2})-([A-Z][a-z]{2})-(\d{4}) Equity ")
DEBT = re.compile(r" Debt Stock Exchange " + " ".join([NUM] * 4) + r" Primary market & others "
                  + " ".join([NUM] * 4) + r" Sub-total " + " ".join([NUM] * 3))  # fmt: skip


def parse_debt(text: str) -> dict[int, float]:
    """Reporting date (yyyymmdd) -> FPIs' net debt investment (the Debt sub-total), rupees crore."""
    t = re.sub(r"<script.*?</script>", " ", text, flags=re.DOTALL)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " "))
    marks = list(DATE.finditer(t))
    out = {}
    for i, m in enumerate(marks):
        block = t[m.start() : marks[i + 1].start() if i + 1 < len(marks) else len(t)]
        d = DEBT.search(block)
        if d is not None:
            out[int(m.group(3)) * 10000 + MONTHS[m.group(2)] * 100 + int(m.group(1))] = amount(d.group(11))
    return out


def monthly_debt() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last NSE trading day t, sum of debt net investment reported in the month
    before t; NaN with no reporting date)."""
    flows: dict[int, float] = {}
    for p in sorted(DATA183.glob("2*.html")):
        flows.update(parse_debt(p.read_text(errors="replace")))
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        t = int(nd[mo == m][-1])
        vals = [v for d, v in flows.items() if d // 100 == m and d < t]
        out[int(m)] = (t, float(sum(vals)) if vals else math.nan)
    return out


def main(stage: str) -> None:
    OUT230.mkdir(parents=True, exist_ok=True)
    reads = r214.readings214(monthly_debt())
    if stage == "check":
        fit = [s for d, s in reads if FIT230[0] <= d // 100 <= FIT230[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "above_median_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT230 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT230 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT230[0] <= d // 100 <= FIT230[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID230:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT230)
            _, xm = monthly(dates, mk, *FIT230)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT230 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT230 / "fit.json", {"grid": rows})
        save(OUT230 / "frozen.json", {"bond_flows": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT230 / "frozen.json").read_text())["bond_flows"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST230)
            _, xm = monthly(dates, mk, *TEST230)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA230),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT230 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
