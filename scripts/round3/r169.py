"""Round 169: the call-put information ratio (docs/round169_plan.md), idea 259.

Round 10's long-short stock-futures book, scored at each monthly expiry by the calls' share of open interest x price x
risk-neutral chance of expiring out of the money, over the next-month options (Hilliard, Hilliard and Wu 2025).
Higher is bought.

Usage: python r169.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid, iv_one

OUT169 = ROOT / "results" / "round169"
N_TESTS169 = 259  # 258 tests to round 168, 1 idea here
ALPHA169 = 0.05 / N_TESTS169
LO, HI = 0.8, 1.1


def ncdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def cpir(opts: np.ndarray, f: float, t: float) -> float:
    """opts rows: strike, is call, close, contracts, open interest. The calls' share of OI x close x Pr(OTM)."""
    sums = {True: 0.0, False: 0.0}
    seen = {True: 0, False: 0}
    for k, call, close, _, oi in opts:
        if not (oi > 0 and close > 0 and LO <= k / f <= HI):
            continue
        is_call = bool(call)
        v = iv_one(float(close), f, float(k), t, is_call)
        if not math.isfinite(v):
            continue
        d2 = (math.log(f / k) - 0.5 * v * v * t) / (v * math.sqrt(t))
        p_otm = 1.0 - ncdf(d2) if is_call else ncdf(d2)
        sums[is_call] += float(oi) * float(close) * p_otm
        seen[is_call] += 1
    total = sums[True] + sums[False]
    if not (seen[True] and seen[False]) or total <= 0:
        return math.nan
    return sums[True] / total


def make_idea(c: Ctx10) -> Idea10:
    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        s, opts = r10._setup(h, sym), h.c.opt.get(h.t, {}).get(sym)  # noqa: SLF001 - round 10's own helper
        if s is None or opts is None:
            return math.nan
        return cpir(opts, *s)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT169, "cpir", idea, ALPHA169, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT169 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT169 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT169, "cpir", idea, ALPHA169, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
