"""Round 194: dear-looking against cheap-looking share prices in stock futures (docs/round194_plan.md), idea 284.

Round 10's long-short stock-futures book, scored at each monthly expiry by the logarithm of the next-expiry future's
price (after Birru and Wang 2016, nominal price illusion). Higher is bought.

Usage: python r194.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, contract, grid, price

OUT194 = ROOT / "results" / "round194"
N_TESTS194 = 284  # 283 tests to round 193, 1 idea here
ALPHA194 = 0.05 / N_TESTS194


def log_price(h: Here, sym: str, q: dict[str, Any]) -> float:
    """The logarithm of the next-expiry future's price on the signal day; NaN without one."""
    p = price(contract(h.c.fut[h.t].get(sym), h.expiry))
    return math.log(p) if math.isfinite(p) and p > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    return Idea10(log_price, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT194, "nominal_price", idea, ALPHA194, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT194 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT194 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT194, "nominal_price", idea, ALPHA194, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
