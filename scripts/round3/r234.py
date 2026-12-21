"""Round 234: Indian metal shares after copper moves (docs/round234_plan.md), idea 324.

At each month's last NSE trading day, copper's (HG=F) return over the last L months from the latest closes dated
before; hold the Nifty Metal basket against a Nifty futures short while it is positive, nothing otherwise (round 6's
hedged book), traded at the next close.

Usage: python r234.py check | fit | gross | test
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
from r215 import latest_before, load_series

OUT234 = ROOT / "results" / "round234"
N_TESTS234 = 324  # 323 tests to round 233, 1 idea here
ALPHA234 = 0.05 / N_TESTS234
FIT234 = (20090101, 20201231)
TEST234 = (20210101, 20261130)
GRID234 = [{"L": 1}, {"L": 3}]


def copper_signs(p: r6.Panel, lag: int) -> tuple[np.ndarray, list[float]]:
    """(month-end day indices, +1 copper rose over the last lag months / 0 not / NaN no reading)."""
    cd, cc = load_series("HG")
    me = r6.month_ends(p.dates)
    out = []
    for i, t in enumerate(me.tolist()):
        if i < lag:
            out.append(math.nan)
            continue
        now = latest_before(cd, cc, int(p.dates[t]))
        then = latest_before(cd, cc, int(p.dates[me[i - lag]]))
        out.append(math.nan if not (math.isfinite(now) and math.isfinite(then)) else (1.0 if now > then else 0.0))
    return me, out


def weights(p: r6.Panel, lag: int) -> r6.Weights:
    me, signs = copper_signs(p, lag)
    picks: list[r6.Pick | None] = [None if not math.isfinite(s) else {"metal": s} for s in signs]
    return r6.hold_choice(len(p.dates), me, picks, ["metal"])


def main(stage: str) -> None:
    OUT234.mkdir(parents=True, exist_ok=True)
    p = r6.load()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID234:
            me, signs = copper_signs(p, g["L"])
            fit = [s for t, s in zip(me.tolist(), signs, strict=True) if FIT234[0] <= p.dates[t] <= FIT234[1]]
            share = sum(math.isfinite(s) for s in fit) / len(fit)
            res[f"L{g['L']}"] = {"months": len(fit), "share_with_reading": share,
                                 "rose_share": float(np.nanmean(fit))}  # fmt: skip
        res["passes_plan_check"] = all(v["share_with_reading"] >= 0.9 for v in res.values())
        save(OUT234 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT234 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        pp = replace(p, cost_scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID234:
            months, x, b = r6.beyond(pp, r6.book6(pp, weights(pp, g["L"])), *FIT234)
            s = summarise(months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": b, "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(b, 2))
        if stage == "gross":
            save(OUT234 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(GRID234, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT234 / "fit.json", {"grid": rows})
        save(OUT234 / "frozen.json", {"copper_metal": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else best["L"])
        return
    if stage == "test":
        rule = json.loads((OUT234 / "frozen.json").read_text())["copper_metal"]
        if rule is None:
            raise SystemExit("nothing frozen")
        lag, beta = int(rule["L"]), float(rule["beta"])

        def run(scale: float) -> tuple[np.ndarray, np.ndarray]:
            pp = replace(p, cost_scale=scale)
            months, x, _ = r6.beyond(pp, r6.book6(pp, weights(pp, lag)), *TEST234, beta)
            return months, x

        m, x = run(1.0)
        _, x15 = run(1.5)
        out = {"rule": {"L": lag, "beta": beta}, **judge(m, x, x15, ALPHA234),
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT234 / "test.json", out)
        print({c: out[c] for c in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
