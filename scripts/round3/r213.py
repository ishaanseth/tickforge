"""Round 213: India against emerging markets, turned round (docs/round213_plan.md), idea 303.

Round 212's reading, with the sign turned: long the Nifty future while India's dollar return over the twelve months
before the current month trailed the EEM ETF's; otherwise flat or short. Traded at the next close (METHOD rule 1).

Usage: python r213.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r212
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT213 = ROOT / "results" / "round213"
N_TESTS213 = 303  # 302 tests to round 212, 1 idea here
ALPHA213 = 0.05 / N_TESTS213
FIT213, TEST213 = r212.FIT212, r212.TEST212
MAX_SKIP = r212.MAX_SKIP
GRID213 = r212.GRID212


def readings213() -> list[tuple[int, float]]:
    """Round 212's readings with the sign turned: +1 India behind EEM, -1 ahead."""
    return [(d, -s if math.isfinite(s) else s) for d, s in r212.readings212()]


def main(stage: str) -> None:
    OUT213.mkdir(parents=True, exist_ok=True)
    reads = readings213()
    if stage == "check":
        fit = [s for d, s in reads if FIT213[0] <= d // 100 <= FIT213[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "india_behind_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT213 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT213 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT213[0] <= d // 100 <= FIT213[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID213:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT213)
            _, xm = monthly(dates, mk, *FIT213)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT213 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT213 / "fit.json", {"grid": rows})
        save(OUT213 / "frozen.json", {"india_lagged": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT213 / "frozen.json").read_text())["india_lagged"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST213)
            _, xm = monthly(dates, mk, *TEST213)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA213),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT213 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
