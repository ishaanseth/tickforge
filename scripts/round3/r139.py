"""Round 139: the Nifty after low tail risk (docs/round139_plan.md), idea 229, chosen from round 138's fit.

Round 138's monthly tail-risk readings with the sign reversed: long the Nifty future while the latest reading is at or
below the median of earlier months; otherwise flat or short.

Usage: python r139.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys

import numpy as np
import r138
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build

OUT139 = ROOT / "results" / "round139"
N_TESTS139 = 229  # 228 tests to round 138, 1 idea here
ALPHA139 = 0.05 / N_TESTS139
GRID139 = [{"high": "flat"}, {"high": "short"}]


def reversed_reads(reads: list[tuple[int, float]]) -> list[tuple[int, float]]:
    return [(d, -s if math.isfinite(s) else s) for d, s in reads]


def main(stage: str) -> None:
    OUT139.mkdir(parents=True, exist_ok=True)
    if not json.loads((r138.OUT138 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("round 138's data check failed")
    reads = reversed_reads(r138.readings(r138.monthly_tail()))
    dates0 = build("nifty").dates
    lo, hi = r138.FIT138
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if lo <= d // 100 <= hi]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID139:
            dates, net, mk = r138.daily(r138.positions(dates0, reads, g["high"]), scale)
            ms, x = r138.monthly(dates, net, lo, hi)
            _, xm = r138.monthly(dates, mk, lo, hi)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= r138.MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT139 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT139 / "fit.json", {"grid": rows})
        save(OUT139 / "frozen.json", {"low_tail": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT139 / "frozen.json").read_text())["low_tail"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = r138.daily(r138.positions(dates0, reads, rule["high"]), scale)
            ms, x = r138.monthly(dates, net, *r138.TEST138)
            _, xm = r138.monthly(dates, mk, *r138.TEST138)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        sel = {"2021_2023": (ms <= 202312), "2024_on": (ms >= 202401)}
        out = {"rule": {"high": rule["high"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA139),
               "double_costs": summarise(ms, xs[2.0]),
               "halves": {k: summarise(ms[v], xs[1.0][v]) for k, v in sel.items()},
               "monthly": [[int(a), float(b)] for a, b in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT139 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                   "passes")})  # fmt: skip
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
