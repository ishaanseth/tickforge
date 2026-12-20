"""Round 134: reversal among drifting shares (docs/round134_plan.md), idea 224.

Round 10's long-short stock-futures book; only shares with more than 60% up days over the last 63 share-file days are
scored, by minus their return over the last 21 days (after Singha 2025, arXiv 2511.12490). Higher is bought.

Usage: python r134.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r8
import r10
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid
from r133 import DIR133

OUT134 = ROOT / "results" / "round134"
N_TESTS134 = 224  # 223 tests to round 133, 1 idea here
ALPHA134 = 0.05 / N_TESTS134
DRIFT_DAYS, MIN_DRIFT_DAYS, DRIFT_SHARE = 63, 55, 0.60
REV_DAYS, MIN_REV_DAYS = 21, 18


def drift_reversal(r: np.ndarray) -> float:
    """r: daily returns ending at the signal day. Minus the last 21 days' return if the share drifts up, else NaN."""
    if len(r) < DRIFT_DAYS:
        return math.nan
    w = r[-DRIFT_DAYS:]
    ok = np.isfinite(w)
    if ok.sum() < MIN_DRIFT_DAYS or float((w[ok] > 0).mean()) <= DRIFT_SHARE:
        return math.nan
    v = r[-REV_DAYS:]
    okv = np.isfinite(v)
    if okv.sum() < MIN_REV_DAYS:
        return math.nan
    return -float(np.prod(1.0 + v[okv]) - 1.0)


def load_cash(c: Ctx10) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    panel = r8.load()
    old = getattr(r10, "DATA9")  # noqa: B009 - r10 imports it from r9 without re-exporting it
    setattr(r10, "DATA9", DIR133)  # noqa: B010 - round 133's matcher cache, on round 8's calendar
    try:
        cash = r10.cash_by_symbol(panel.dates, {s for day in c.fut for s in day})
    finally:
        setattr(r10, "DATA9", old)  # noqa: B010
    return panel.dates, cash


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = load_cash(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        x = cash.get(sym)
        if x is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        return drift_reversal(x[:end])

    return Idea10(score, grid(n=(5, 10)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT134, "drift_reversal", idea, ALPHA134, c)
        fit_ps = [p for p in r10.periods10(c) if r10.FIT10[0] <= p.month <= r10.FIT10[1]]
        counts = [len(r10.scores(c, p, idea, idea.grid[0])) for p in fit_ps]
        res["periods_below_40"] = sum(1 for n in counts if n < 40)
        res["n5_ok"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        res["n10_ok"] = bool(res["periods_below_40"] <= 0.1 * res["fit_periods"])
        res["passes_plan_check"] = res["n5_ok"]
        save(OUT134 / "data_check.json", res)
        print(json.dumps(res))
        return
    dc = json.loads((OUT134 / "data_check.json").read_text())
    if dc["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    if not dc["n10_ok"]:
        idea = Idea10(idea.score, grid(n=(5,)))
    res = futbook.run(stage, OUT134, "drift_reversal", idea, ALPHA134, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
