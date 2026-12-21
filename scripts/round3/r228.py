"""Round 228: following foreign investors into sectors, 2016 to 2020 (docs/round228_plan.md), idea 318.

Round 227's rule unchanged, fitted on the years where NSDL lists its fortnightly sector reports. Data: NSDL's public
FPI pages.

Usage: python r228.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r6
import r227
from pit import judge
from r3common import ROOT, save, summarise

OUT228 = ROOT / "results" / "round228"
N_TESTS228 = 318  # 317 tests to round 227, 1 idea here
ALPHA228 = 0.05 / N_TESTS228
FIT228 = (20160101, 20201231)
TEST228 = (20210101, 20261130)
FIRST228 = 20151101  # reports read from here, so the three-report setting has its history in January 2016


def main(stage: str) -> None:
    OUT228.mkdir(parents=True, exist_ok=True)
    p = r6.load()
    if stage == "check":
        reps = r227.load_reports(*FIT228)
        expected = 2 * 12 * 5
        res: dict[str, Any] = {"parsed_all_sectors": len(reps), "expected": expected, "share": len(reps) / expected}
        res["passes_plan_check"] = res["share"] >= 0.9
        save(OUT228 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT228 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        reps = r227.load_reports(FIRST228, FIT228[1])
        pp = replace(p, cost_scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in r227.GRID227:
            r = r6.book6(pp, r227.weights(pp, reps, g["f"], g["k"]))
            months, x, b = r6.beyond(pp, r, *FIT228)
            s = summarise(months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": b, "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(b, 2))
        if stage == "gross":
            save(OUT228 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(r227.GRID227, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT228 / "fit.json", {"grid": rows})
        save(OUT228 / "frozen.json", {"sector_flows": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else {k: best[k] for k in ("f", "k")})
        return
    if stage == "test":
        rule = json.loads((OUT228 / "frozen.json").read_text())["sector_flows"]
        if rule is None:
            raise SystemExit("nothing frozen")
        reps = r227.load_reports(FIRST228, TEST228[1])
        f, k, beta = int(rule["f"]), int(rule["k"]), float(rule["beta"])

        def run(scale: float) -> tuple[np.ndarray, np.ndarray]:
            pp = replace(p, cost_scale=scale)
            months, x, _ = r6.beyond(pp, r6.book6(pp, r227.weights(pp, reps, f, k)), *TEST228, beta)
            return months, x

        m, x = run(1.0)
        _, x15 = run(1.5)
        out = {"rule": {"f": f, "k": k, "beta": beta}, **judge(m, x, x15, ALPHA228),
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT228 / "test.json", out)
        print({c: out[c] for c in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
