"""Round 153: timing the Nifty with the 52-week and record highs (docs/round153_plan.md), idea 243.

Each calendar month, the Sensex's nearness to its 52-week high less its nearness to its record high (Li and Yu 2012).
Long the Nifty future while the latest reading is above the median of earlier months; otherwise flat or short. Read
at a month's last close, traded at the next close (METHOD rule 1).

Usage: python r153.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build, read
from r138 import daily, monthly, positions, readings

OUT153 = ROOT / "results" / "round153"
N_TESTS153 = 243  # 242 tests to round 152, 1 idea here
ALPHA153 = 0.05 / N_TESTS153
FIT153 = (201001, 202012)
TEST153 = (202101, 202611)
WINDOW52, MIN_HISTORY_DAYS = 252, 252
MAX_SKIP = 0.10
GRID153 = [{"low": "flat"}, {"low": "short"}]


def anchor_score(closes: np.ndarray) -> float:
    """closes: every Sensex close from July 1997 up to the reading day. x52 - xmax (Li and Yu 2012)."""
    c = closes[np.isfinite(closes)]
    if len(c) < MIN_HISTORY_DAYS:
        return math.nan
    last = float(c[-1])
    return last / float(c[-WINDOW52:].max()) - last / float(c.max())


def monthly_anchor() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last Nifty trading day, the anchor score from Sensex closes to that day)."""
    sd, _, sc = read("sensex")
    nd = build("nifty").dates
    mo = nd // 100
    out = {}
    for m in np.unique(mo).tolist():
        day = int(nd[mo == m][-1])
        k = int(np.searchsorted(sd, day, side="right"))
        out[int(m)] = (day, anchor_score(sc[:k]))
    return out


def main(stage: str) -> None:
    OUT153.mkdir(parents=True, exist_ok=True)
    reads = readings(monthly_anchor())
    if stage == "check":
        fit = [s for d, s in reads if FIT153[0] <= d // 100 <= FIT153[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "up_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT153 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT153 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT153[0] <= d // 100 <= FIT153[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID153:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT153)
            _, xm = monthly(dates, mk, *FIT153)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT153 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT153 / "fit.json", {"grid": rows})
        save(OUT153 / "frozen.json", {"anchor": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT153 / "frozen.json").read_text())["anchor"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST153)
            _, xm = monthly(dates, mk, *TEST153)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA153),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT153 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
