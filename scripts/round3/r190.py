"""Round 190: fading foreign investors' daily flows, held longer (docs/round190_plan.md), idea 280.

Round 183's reading (the sum of FPIs' last 5 reported daily net equity flows against its 250-day median) with the
position turned round: short the Nifty future when the reading is up, long when down, read every H trading days and
traded at the next close (METHOD rule 1).

Usage: python r190.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, save, summarise
from r5common import build
from r183 import flow_sums, readings, series

OUT190 = ROOT / "results" / "round190"
N_TESTS190 = 280  # 279 tests to round 189, 1 idea here
ALPHA190 = 0.05 / N_TESTS190
FIT190 = (201101, 202012)
TEST190 = (202101, 202611)
GRID190: list[dict[str, Any]] = [{"hold": 20}, {"hold": 60}]


def faded(days: np.ndarray, x: np.ndarray, hold: int) -> list[tuple[int, float]]:
    """Round 183's readings with the sign turned round."""
    return [(d, -s if math.isfinite(s) else s) for d, s in readings(days, x, hold)]


def unheld(reads: list[tuple[int, float]], ms: np.ndarray) -> float:
    """Share of months whose position in force at the month's end comes from no valid reading."""
    rd = np.array([d for d, _ in reads])
    val = np.array([v for _, v in reads])
    bad = 0
    for m in ms.tolist():
        k = int(np.searchsorted(rd, m * 100 + 99, side="right")) - 1
        bad += k < 0 or not math.isfinite(val[k])
    return bad / len(ms)


def main(stage: str) -> None:
    OUT190.mkdir(parents=True, exist_ok=True)
    days, x = flow_sums()
    dates0 = build("nifty").dates
    if stage == "check":
        reads = faded(days, x, 1)
        fit = [s for d, s in reads if FIT190[0] <= d // 100 <= FIT190[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        res = {"fit_days": len(fit), "share_with_reading": share, "passes_plan_check": share >= 0.9}
        save(OUT190 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT190 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID190:
            reads = faded(days, x, g["hold"])
            ms, xb, beta = series(dates0, reads, *FIT190, scale)
            skip = unheld(reads, ms)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= 0.10)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT190 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT190 / "fit.json", {"grid": rows})
        save(OUT190 / "frozen.json", {"fpi_fade": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT190 / "frozen.json").read_text())["fpi_fade"]
        if rule is None:
            raise SystemExit("nothing frozen")
        reads = faded(days, x, int(rule["hold"]))
        beta = float(rule["beta"])
        xs = {sc: series(dates0, reads, *TEST190, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"hold": rule["hold"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA190),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT190 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
