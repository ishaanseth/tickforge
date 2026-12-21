"""Round 170: four weak fit-year signals combined (docs/round170_plan.md), idea 260.

Round 10's long-short stock-futures book, scored by the mean centred rank of rounds 146, 148, 158 and 169's scores
(at least 3 of the 4). Higher is bought.

Usage: python r170.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r146
import r148
import r158
import r169
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT170 = ROOT / "results" / "round170"
N_TESTS170 = 260  # 259 tests to round 169, 1 idea here
ALPHA170 = 0.05 / N_TESTS170
MIN_SIGNALS = 3


def centred_ranks(x: dict[str, float]) -> dict[str, float]:
    """Centred ranks from -0.5 to +0.5 over the finite values, ties sharing the average rank."""
    keys = [k for k, v in x.items() if math.isfinite(v)]
    if len(keys) < 2:
        return {}
    v = np.array([x[k] for k in keys])
    order = np.argsort(v, kind="mergesort")
    ranks = np.empty(len(v))
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        ranks[order[i : j + 1]] = (i + j) / 2.0
        i = j + 1
    return dict(zip(keys, (ranks / (len(v) - 1) - 0.5).tolist(), strict=True))


def combine(parts: list[dict[str, float]]) -> dict[str, float]:
    """The mean centred rank over the parts a stock has, if it has at least MIN_SIGNALS."""
    ranked = [centred_ranks(p) for p in parts]
    out = {}
    for k in set().union(*ranked):
        have = [r[k] for r in ranked if k in r]
        if len(have) >= MIN_SIGNALS:
            out[k] = float(np.mean(have))
    return out


def make_idea(c: Ctx10) -> Idea10:
    ideas = [r146.make_idea(c), r148.make_idea(c), r158.make_idea(c), r169.make_idea(c)]
    cache: dict[int, dict[str, float]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        if h.t not in cache:
            syms = sorted(c.fut[h.t])
            cache[h.t] = combine([{s: i.score(h, s, q) for s in syms} for i in ideas])
        return cache[h.t].get(sym, math.nan)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT170, "combined", idea, ALPHA170, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT170 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT170 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT170, "combined", idea, ALPHA170, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
