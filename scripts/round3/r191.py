"""Round 191: fading only extreme weeks of foreign investors' daily flows (docs/round191_plan.md), idea 281.

Round 183's reading (the sum of FPIs' last 5 reported daily net equity flows), read every 5 trading days: short the
Nifty future above the q-th percentile of the previous 250 readings, long below the (100 - q)-th, flat between,
traded at the next close (METHOD rule 1).

Usage: python r191.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r138
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r183 import flow_sums

OUT191 = ROOT / "results" / "round191"
N_TESTS191 = 281  # 280 tests to round 190, 1 idea here
ALPHA191 = 0.05 / N_TESTS191
FIT191 = (201101, 202012)
TEST191 = (202101, 202611)
GRID191: list[dict[str, Any]] = [{"q": 80}, {"q": 90}]
HOLD, MEDIAN_DAYS, MIN_PAST = 5, 250, 200


def extremes(days: np.ndarray, x: np.ndarray, q: float) -> list[tuple[int, float]]:
    """(day, -1 above the q-th percentile / +1 below the (100 - q)-th / 0 between / NaN) every HOLD file days."""
    out = []
    for i in range(0, len(days), HOLD):
        past = x[max(0, i - MEDIAN_DAYS) : i]
        past = past[np.isfinite(past)]
        if not math.isfinite(x[i]) or len(past) < MIN_PAST:
            out.append((int(days[i]), math.nan))
            continue
        hi, lo = np.percentile(past, [q, 100 - q])
        out.append((int(days[i]), -1.0 if x[i] > hi else (1.0 if x[i] < lo else 0.0)))
    return out


def positions3(dates: np.ndarray, reads: list[tuple[int, float]]) -> np.ndarray:
    """w[t] held from close t-1 to close t; a reading at close d is traded at close d+1 and held from day d+2."""
    w = np.full(len(dates), np.nan)
    at = {int(d): i for i, d in enumerate(dates.tolist())}
    for k, (d, s) in enumerate(reads):
        if d not in at:
            continue
        i = at[d]
        end = at.get(reads[k + 1][0], len(dates) - 2) + 2 if k + 1 < len(reads) else len(dates)
        w[i + 2 : end] = s
    return w


def series3(reads: list[tuple[int, float]], lo: int, hi: int, scale: float,
            beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float]:  # fmt: skip
    dates0 = build("nifty").dates
    dates, net, mk = r138.daily(positions3(dates0, reads), scale)
    ms, x = r138.monthly(dates, net, lo, hi)
    _, xm = r138.monthly(dates, mk, lo, hi)
    xb, b = excess_over_market(ms, x, xm, beta)
    return ms, xb, b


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
    OUT191.mkdir(parents=True, exist_ok=True)
    days, x = flow_sums()
    if stage == "check":
        reads = extremes(days, x, 90)
        fit = [s for d, s in reads if FIT191[0] <= d // 100 <= FIT191[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        res = {"fit_days": len(fit), "share_with_reading": share, "passes_plan_check": share >= 0.9}
        save(OUT191 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT191 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID191:
            reads = extremes(days, x, g["q"])
            ms, xb, beta = series3(reads, *FIT191, scale)
            skip = unheld(reads, ms)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= 0.10)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT191 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT191 / "fit.json", {"grid": rows})
        save(OUT191 / "frozen.json", {"fpi_extreme": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT191 / "frozen.json").read_text())["fpi_extreme"]
        if rule is None:
            raise SystemExit("nothing frozen")
        reads = extremes(days, x, float(rule["q"]))
        beta = float(rule["beta"])
        xs = {sc: series3(reads, *TEST191, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"q": rule["q"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA191),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT191 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
