"""Round 232: the Nifty in results season (docs/round232_plan.md), idea 322.

At each month's last NSE trading day, +1 when the next month is in results season (January, February, April, May,
July, August, October, November) and -1 otherwise. Long the Nifty future while +1, flat or short otherwise, traded at
the next close (METHOD rule 1).

Usage: python r232.py check | fit | gross | test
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

OUT232 = ROOT / "results" / "round232"
N_TESTS232 = 322  # 321 tests to round 231, 1 idea here
ALPHA232 = 0.05 / N_TESTS232
FIT232 = (200901, 202012)
TEST232 = (202101, 202611)
MAX_SKIP = 0.10
GRID232 = [{"low": "flat"}, {"low": "short"}]
SEASON = (1, 2, 4, 5, 7, 8, 10, 11)


def season_sign(yyyymm: int) -> float:
    """+1 if the month after yyyymm is a results-season month, else -1."""
    nxt = yyyymm % 100 % 12 + 1
    return 1.0 if nxt in SEASON else -1.0


def readings232() -> list[tuple[int, float]]:
    nd = build("nifty").dates
    mo = nd // 100
    return [(int(nd[mo == m][-1]), season_sign(int(m))) for m in np.unique(mo).tolist()]


def main(stage: str) -> None:
    OUT232.mkdir(parents=True, exist_ok=True)
    reads = readings232()
    if stage == "check":
        fit = [s for d, s in reads if FIT232[0] <= d // 100 <= FIT232[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "season_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT232 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT232 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT232[0] <= d // 100 <= FIT232[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID232:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT232)
            _, xm = monthly(dates, mk, *FIT232)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT232 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT232 / "fit.json", {"grid": rows})
        save(OUT232 / "frozen.json", {"results_season": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT232 / "frozen.json").read_text())["results_season"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST232)
            _, xm = monthly(dates, mk, *TEST232)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA232),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT232 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
