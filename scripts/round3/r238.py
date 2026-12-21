"""Round 238: Indian pharma shares after the rupee weakens (docs/round238_plan.md), idea 328.

At each month's last NSE trading day, the dollar-rupee rate's change over the last L months (round 6's closes dated
before each day); hold the Nifty Pharma basket against a Nifty futures short while the dollar rose, nothing otherwise
(round 6's hedged book), traded at the next close.

Usage: python r238.py check | fit | gross | test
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

OUT238 = ROOT / "results" / "round238"
N_TESTS238 = 328  # 327 tests to round 237, 1 idea here
ALPHA238 = 0.05 / N_TESTS238
FIT238 = (20090101, 20201231)
TEST238 = (20210101, 20261130)
GRID238 = [{"L": 1}, {"L": 3}]


def rupee_signs(p: r6.Panel, lag: int) -> tuple[np.ndarray, list[float]]:
    """(month-end day indices, +1 the dollar rose against the rupee over the last lag months / 0 not / NaN)."""
    me = r6.month_ends(p.dates)
    out = []
    for i, t in enumerate(me.tolist()):
        if i < lag:
            out.append(math.nan)
            continue
        now, then = float(p.usd[t]), float(p.usd[me[i - lag]])
        out.append(math.nan if not (math.isfinite(now) and math.isfinite(then)) else (1.0 if now > then else 0.0))
    return me, out


def weights(p: r6.Panel, lag: int) -> r6.Weights:
    me, signs = rupee_signs(p, lag)
    picks: list[r6.Pick | None] = [None if not math.isfinite(s) else {"pharma": s} for s in signs]
    return r6.hold_choice(len(p.dates), me, picks, ["pharma"])


def main(stage: str) -> None:
    OUT238.mkdir(parents=True, exist_ok=True)
    p = r6.load()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID238:
            me, signs = rupee_signs(p, g["L"])
            fit = [s for t, s in zip(me.tolist(), signs, strict=True) if FIT238[0] <= p.dates[t] <= FIT238[1]]
            share = sum(math.isfinite(s) for s in fit) / len(fit)
            res[f"L{g['L']}"] = {"months": len(fit), "share_with_reading": share,
                                 "rose_share": float(np.nanmean(fit))}  # fmt: skip
        res["passes_plan_check"] = all(v["share_with_reading"] >= 0.9 for v in res.values())
        save(OUT238 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT238 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        pp = replace(p, cost_scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID238:
            months, x, b = r6.beyond(pp, r6.book6(pp, weights(pp, g["L"])), *FIT238)
            s = summarise(months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": b, "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(b, 2))
        if stage == "gross":
            save(OUT238 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(GRID238, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT238 / "fit.json", {"grid": rows})
        save(OUT238 / "frozen.json", {"rupee_pharma": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else best["L"])
        return
    if stage == "test":
        rule = json.loads((OUT238 / "frozen.json").read_text())["rupee_pharma"]
        if rule is None:
            raise SystemExit("nothing frozen")
        lag, beta = int(rule["L"]), float(rule["beta"])

        def run(scale: float) -> tuple[np.ndarray, np.ndarray]:
            pp = replace(p, cost_scale=scale)
            months, x, _ = r6.beyond(pp, r6.book6(pp, weights(pp, lag)), *TEST238, beta)
            return months, x

        m, x = run(1.0)
        _, x15 = run(1.5)
        out = {"rule": {"L": lag, "beta": beta}, **judge(m, x, x15, ALPHA238),
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT238 / "test.json", out)
        print({c: out[c] for c in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
