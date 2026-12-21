"""Round 201: the month's losers in stock futures over the next month's first week (docs/round201_plan.md), idea 291.

At each month's last F&O file day t, buy the futures of the N shares that fell most over the month at the close of
t + 1 and sell them at the close of t + 6, against a Nifty futures short of the same value (METHOD rule 1).

Usage: python r201.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from itertools import pairwise
from typing import Any

import numpy as np
import r10
import r134
from pit import judge
from r3common import ROOT, excess_over_market, qualifies, save, summarise
from r5common import align, build, market, side_costs
from r10 import Ctx10, price, side_cost10

OUT201 = ROOT / "results" / "round201"
N_TESTS201 = 291  # 290 tests to round 200, 1 idea here
ALPHA201 = 0.05 / N_TESTS201
FIT201 = (201607, 202012)
TEST201 = (202101, 202611)
GRID201: list[dict[str, Any]] = [{"n": 10}, {"n": 20}]
HOLD, MIN_DAYS = 5, 15


def month_ends(days: np.ndarray) -> list[int]:
    """Indices of the last file day of each calendar month."""
    mo = days // 100
    return [int(i) for i in np.flatnonzero(np.r_[mo[1:] != mo[:-1], True])]


def contract_after(rows: np.ndarray | None, day: int) -> np.ndarray | None:
    """The contract with the nearest expiry on or after day."""
    if rows is None or not len(rows):
        return None
    ok = rows[:, 0] >= day
    if not ok.any():
        return None
    k = np.flatnonzero(ok)[int(np.argmin(rows[ok, 0]))]
    out: np.ndarray = rows[k]
    return out


def futures_return(c: Ctx10, sym: str, e: int, x: int) -> float:
    """The return from close e to close x of sym's contract expiring on or after day x; NaN without both prices."""
    row = contract_after(c.fut[e].get(sym), int(c.days[x]))
    if row is None:
        return math.nan
    rx = c.fut[x].get(sym)
    if rx is None:
        return math.nan
    same = rx[rx[:, 0] == row[0]]
    p0, p1 = price(row), price(same[0]) if len(same) else math.nan
    return p1 / p0 - 1.0 if math.isfinite(p0) and math.isfinite(p1) and p0 > 0 else math.nan


def events(c: Ctx10) -> list[dict[str, Any]]:
    """Per month: the signal day, entry, exit, and each eligible share's month return and futures return."""
    dates, cash = r134.load_cash(c)
    ends = month_ends(c.days)
    out = []
    for prev, t in pairwise(ends):
        e, x = t + 1, t + 1 + HOLD
        if x >= len(c.days):
            break
        lo = int(np.searchsorted(dates, int(c.days[prev]), side="right"))
        hi = int(np.searchsorted(dates, int(c.days[t]), side="right"))
        rows = {}
        for sym in sorted(c.fut[t]):
            r = cash.get(sym)
            if r is None:
                continue
            w = r[lo:hi]
            ok = np.isfinite(w)
            if ok.sum() < MIN_DAYS:
                continue
            f = futures_return(c, sym, e, x)
            if math.isfinite(f):
                rows[sym] = (float(np.prod(1.0 + w[ok]) - 1.0), f)
        out.append({"t": t, "e": e, "x": x, "rows": rows})
    return out


def series(c: Ctx10, ev: list[dict[str, Any]], n: int, lo: int, hi: int, scale: float,
           beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float, int]:  # fmt: skip
    m = build("nifty")
    rc = align(c.days, m.dates, m.rc)
    mk = align(c.days, m.dates, market(m))
    nbuy, nsell = side_costs("nifty", scale)
    cost = side_cost10(scale) + nbuy + nsell
    ms, xs, xm, skipped = [], [], [], 0
    for v in ev:
        month = int(c.days[v["x"]]) // 100
        if not lo <= month <= hi:
            continue
        ms.append(month)
        rows = v["rows"]
        hedge = float(np.prod(1.0 + np.nan_to_num(rc[v["e"] + 1 : v["x"] + 1])) - 1.0)
        xm.append(float(np.prod(1.0 + np.nan_to_num(mk[v["e"] + 1 : v["x"] + 1])) - 1.0))
        if len(rows) < 4 * n:
            xs.append(0.0)
            skipped += 1
            continue
        pick = sorted(rows, key=lambda s: (rows[s][0], s))[:n]
        xs.append(float(np.mean([rows[s][1] for s in pick])) - hedge - cost)
    months = np.array(ms, dtype=np.int64)
    xb, b = excess_over_market(months, np.array(xs), np.array(xm), beta)
    return months, xb, b, skipped


def main(stage: str) -> None:
    OUT201.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ev = events(c)
    if stage == "check":
        fit = [v for v in ev if FIT201[0] <= int(c.days[v["x"]]) // 100 <= FIT201[1]]
        counts = [len(v["rows"]) for v in fit]
        below = sum(1 for k in counts if k < 4 * 20)
        res = {"fit_months": len(fit), "median_scored": float(np.median(counts)), "min_scored": min(counts),
               "months_below_4n": below, "passes_plan_check": bool(below <= 0.1 * len(fit))}  # fmt: skip
        save(OUT201 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT201 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID201:
            ms, xb, beta, skipped = series(c, ev, g["n"], *FIT201, scale)
            s = summarise(ms, xb)
            skip = skipped / len(ms)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": bool(qualifies(s) and skip <= 0.1),
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT201 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT201 / "fit.json", {"grid": rows})
        save(OUT201 / "frozen.json", {"month_losers": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT201 / "frozen.json").read_text())["month_losers"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {sc: series(c, ev, int(rule["n"]), *TEST201, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"n": rule["n"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA201),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT201 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
