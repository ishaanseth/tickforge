"""Round 236: midcaps against the Nifty after fear (docs/round236_plan.md), idea 326.

At each month's last NSE trading day, India VIX's close against the median or 75th percentile of the previous 24
month-end closes; hold the Nifty Midcap 50 basket against a Nifty futures short while it is above, nothing otherwise
(round 6's hedged book), traded at the next close.

Usage: python r236.py check | fit | gross | test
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

OUT236 = ROOT / "results" / "round236"
N_TESTS236 = 326  # 325 tests to round 235, 1 idea here
ALPHA236 = 0.05 / N_TESTS236
FIT236 = (20100101, 20201231)
TEST236 = (20210101, 20261130)
GRID236 = [{"q": 50}, {"q": 75}]


def signs(p: r6.Panel, q: int) -> tuple[np.ndarray, list[float]]:
    """(month-end day indices, 1 hold the midcaps / 0 not / NaN no reading)."""
    me = r6.month_ends(p.dates)
    v = [float(p.nifty.vix[t]) for t in me.tolist()]
    out = []
    for i, x in enumerate(v):
        past = [y for y in v[max(0, i - 24) : i] if math.isfinite(y)]
        if not math.isfinite(x) or len(past) < 20:
            out.append(math.nan)
        else:
            out.append(1.0 if x > float(np.percentile(past, q)) else 0.0)
    return me, out


def weights(p: r6.Panel, q: int) -> r6.Weights:
    me, s = signs(p, q)
    picks: list[r6.Pick | None] = [None if not math.isfinite(x) else {"mid50": x} for x in s]
    return r6.hold_choice(len(p.dates), me, picks, ["mid50"])


def main(stage: str) -> None:
    OUT236.mkdir(parents=True, exist_ok=True)
    p = r6.load()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID236:
            me, sg = signs(p, g["q"])
            fit = [s for t, s in zip(me.tolist(), sg, strict=True) if FIT236[0] <= p.dates[t] <= FIT236[1]]
            share = sum(math.isfinite(s) for s in fit) / len(fit)
            res[f"q{g['q']}"] = {"months": len(fit), "share_with_reading": share,
                                 "hold_share": float(np.nanmean(fit))}  # fmt: skip
        res["passes_plan_check"] = all(v["share_with_reading"] >= 0.9 for v in res.values())
        save(OUT236 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT236 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        pp = replace(p, cost_scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID236:
            months, x, b = r6.beyond(pp, r6.book6(pp, weights(pp, g["q"])), *FIT236)
            s = summarise(months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": b, "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(b, 2))
        if stage == "gross":
            save(OUT236 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(GRID236, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT236 / "fit.json", {"grid": rows})
        save(OUT236 / "frozen.json", {"midcaps_fear": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else best["q"])
        return
    if stage == "test":
        rule = json.loads((OUT236 / "frozen.json").read_text())["midcaps_fear"]
        if rule is None:
            raise SystemExit("nothing frozen")
        q, beta = int(rule["q"]), float(rule["beta"])

        def run(scale: float) -> tuple[np.ndarray, np.ndarray]:
            pp = replace(p, cost_scale=scale)
            months, x, _ = r6.beyond(pp, r6.book6(pp, weights(pp, q)), *TEST236, beta)
            return months, x

        m, x = run(1.0)
        _, x15 = run(1.5)
        out = {"rule": {"q": q, "beta": beta}, **judge(m, x, x15, ALPHA236),
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT236 / "test.json", out)
        print({c: out[c] for c in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
