"""Round 226: the Nifty and Bank Nifty skew premiums held together (docs/round226_plan.md), idea 316.

Each monthly expiry, half a rupee of notional in round 219's Nifty risk reversal (put x below sold, call x above
bought) and half in round 224's Bank Nifty one, each judged beyond its own index with its own fit-year beta.

Usage: python r226.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r7
import r219
import r224
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise

OUT226 = ROOT / "results" / "round226"
N_TESTS226 = 316  # 315 tests to round 225, 1 idea here
ALPHA226 = 0.05 / N_TESTS226
FIT226 = (200901, 202012)
TEST226 = (202101, 202611)
MAX_SKIP = 0.10
GRID226 = (0.03, 0.05)

Leg = tuple[np.ndarray, np.ndarray, np.ndarray]


def legs(cn: r7.Ctx, cb: r224.Ctx224, x: float, lo: int, hi: int) -> tuple[Leg, Leg]:
    mn, rn, kn, _, _ = r219.run(cn, x, lo, hi)
    mb, rb, kb, _, _ = r224.run(cb, x, lo, hi)
    return (mn, rn, kn), (mb, rb, kb)


def combine(n: Leg, b: Leg, beta_n: float, beta_b: float) -> tuple[np.ndarray, np.ndarray, int]:
    """(months, book returns beyond the markets, months with a half missing): half of each leg's return less its beta
    times its own market, a missing half counting as zero."""
    xn = dict(zip(n[0].tolist(), (0.5 * (n[1] - beta_n * n[2])).tolist(), strict=True))
    xb = dict(zip(b[0].tolist(), (0.5 * (b[1] - beta_b * b[2])).tolist(), strict=True))
    months = sorted(set(xn) | set(xb))
    out = np.array([xn.get(m, 0.0) + xb.get(m, 0.0) for m in months])
    missing = sum(1 for m in months if m not in xn or m not in xb)
    return np.array(months, dtype=np.int64), out, missing


def main(stage: str) -> None:
    OUT226.mkdir(parents=True, exist_ok=True)
    cn, cb = r7.load_ctx(), r224.load()
    if stage == "check":
        res: dict[str, Any] = {}
        for x in GRID226:
            n, b = legs(cn, cb, x, *FIT226)
            m, _, missing = combine(n, b, 0.0, 0.0)
            res[f"x{x}"] = {"months": len(m), "both_priced_share": 1 - missing / len(m)}
        res["passes_plan_check"] = all(v["both_priced_share"] >= 0.9 for v in res.values())
        save(OUT226 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT226 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for x in GRID226:
            n, b = legs(replace(cn, scale=scale), replace(cb, scale=scale), x, *FIT226)
            beta_n = excess_over_market(n[0], n[1], n[2])[1]
            beta_b = excess_over_market(b[0], b[1], b[2])[1]
            m, xb, missing = combine(n, b, beta_n, beta_b)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and missing / len(m) <= MAX_SKIP)
            rows.append({"x": x, **s, "beta_nifty": beta_n, "beta_bank": beta_b, "missing": missing,
                         "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(m, xb, strict=True)]})  # fmt: skip
            print(stage, x, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], missing,
                  round(beta_n, 3), round(beta_b, 3))  # fmt: skip
        if stage == "gross":
            save(OUT226 / "gross.json", [{"x": r["x"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT226 / "fit.json", {"grid": rows})
        save(OUT226 / "frozen.json", {"both_skew": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else best["x"])
        return
    if stage == "test":
        rule = json.loads((OUT226 / "frozen.json").read_text())["both_skew"]
        if rule is None:
            raise SystemExit("nothing frozen")
        x, bn, bb = float(rule["x"]), float(rule["beta_nifty"]), float(rule["beta_bank"])
        m, xb, _ = combine(*legs(cn, cb, x, *TEST226), bn, bb)
        _, x15, _ = combine(*legs(replace(cn, scale=1.5), replace(cb, scale=1.5), x, *TEST226), bn, bb)
        out = {"rule": {"x": x, "beta_nifty": bn, "beta_bank": bb}, **judge(m, xb, x15, ALPHA226),
               "monthly": [[int(a), float(v)] for a, v in zip(m, xb, strict=True)]}  # fmt: skip
        save(OUT226 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                   "passes")})  # fmt: skip
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
