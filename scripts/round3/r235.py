"""Round 235: the Nifty Next 50 against the Nifty after foreign selling (docs/round235_plan.md), idea 325.

At each month's last NSE trading day, FPIs' net equity investment through the exchanges over the month's NSDL
reporting dates before it; hold the Nifty Next 50 basket against a Nifty futures short while that sum is below the
previous 24 months' median (or below zero), nothing otherwise (round 6's hedged book), traded at the next close.

Usage: python r235.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r6
from pit import judge
from r3common import ROOT, save, summarise
from r183 import DATA183, parse_month

OUT235 = ROOT / "results" / "round235"
N_TESTS235 = 325  # 324 tests to round 234, 1 idea here
ALPHA235 = 0.05 / N_TESTS235
FIT235 = (20120101, 20201231)
TEST235 = (20210101, 20261130)
GRID235 = [{"cut": "median"}, {"cut": "zero"}]


def month_flows(p: r6.Panel) -> tuple[np.ndarray, list[float]]:
    """(month-end day indices, FPI equity flow over the month's reporting dates before that day; NaN if none)."""
    flows: dict[int, float] = {}
    for f in sorted(DATA183.glob("2*.html")):
        flows.update(parse_month(f.read_text(errors="replace")))
    me = r6.month_ends(p.dates)
    out = []
    for t in me.tolist():
        d = int(p.dates[t])
        vals = [v for k, v in flows.items() if k // 100 == d // 100 and k < d]
        out.append(float(sum(vals)) if vals else math.nan)
    return me, out


def signs(p: r6.Panel, cut: str) -> tuple[np.ndarray, list[float]]:
    """(month-end day indices, 1 hold the Next 50 / 0 not / NaN no reading)."""
    me, f = month_flows(p)
    out = []
    for i, v in enumerate(f):
        past = [x for x in f[max(0, i - 24) : i] if math.isfinite(x)]
        if not math.isfinite(v) or (cut == "median" and len(past) < 20):
            out.append(math.nan)
        else:
            level = float(np.median(past)) if cut == "median" else 0.0
            out.append(1.0 if v < level else 0.0)
    return me, out


def weights(p: r6.Panel, cut: str) -> r6.Weights:
    me, s = signs(p, cut)
    picks: list[r6.Pick | None] = [None if not math.isfinite(x) else {"next50": x} for x in s]
    return r6.hold_choice(len(p.dates), me, picks, ["next50"])


def main(stage: str) -> None:
    OUT235.mkdir(parents=True, exist_ok=True)
    p = r6.load()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID235:
            me, sg = signs(p, g["cut"])
            fit = [s for t, s in zip(me.tolist(), sg, strict=True) if FIT235[0] <= p.dates[t] <= FIT235[1]]
            share = sum(math.isfinite(s) for s in fit) / len(fit)
            res[g["cut"]] = {"months": len(fit), "share_with_reading": share,
                                 "hold_share": float(np.nanmean(fit))}  # fmt: skip
        res["passes_plan_check"] = all(v["share_with_reading"] >= 0.9 for v in res.values())
        save(OUT235 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT235 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        pp = replace(p, cost_scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID235:
            months, x, b = r6.beyond(pp, r6.book6(pp, weights(pp, g["cut"])), *FIT235)
            s = summarise(months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": b, "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(b, 2))
        if stage == "gross":
            save(OUT235 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(GRID235, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT235 / "fit.json", {"grid": rows})
        save(OUT235 / "frozen.json", {"next50_flows": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else best["cut"])
        return
    if stage == "test":
        rule = json.loads((OUT235 / "frozen.json").read_text())["next50_flows"]
        if rule is None:
            raise SystemExit("nothing frozen")
        cut, beta = str(rule["cut"]), float(rule["beta"])

        def run(scale: float) -> tuple[np.ndarray, np.ndarray]:
            pp = replace(p, cost_scale=scale)
            months, x, _ = r6.beyond(pp, r6.book6(pp, weights(pp, cut)), *TEST235, beta)
            return months, x

        m, x = run(1.0)
        _, x15 = run(1.5)
        out = {"rule": {"cut": cut, "beta": beta}, **judge(m, x, x15, ALPHA235),
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT235 / "test.json", out)
        print({c: out[c] for c in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
