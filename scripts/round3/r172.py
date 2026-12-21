"""Round 172: momentum ranked against beta (docs/round172_plan.md), idea 262.

Round 10's long-short stock-futures book, scored by the share's compounded return over share-file days t - 251 to
t - 21, regressed each period on the stocks' 252-day betas; the residual is the score. Higher is bought.

Usage: python r172.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import betaneutral
import futbook
import numpy as np
import r10
import r134
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid
from r150 import market_on

OUT172 = ROOT / "results" / "round172"
N_TESTS172 = 262  # 261 tests to round 171, 1 idea here
ALPHA172 = 0.05 / N_TESTS172
LOOK, SKIP, MIN_VALID = 252, 21, 200


def momentum(r: np.ndarray) -> float:
    """r: the last LOOK days' returns, oldest first. Compounded over all but the last SKIP days."""
    if len(r) < LOOK:
        return math.nan
    x = r[: LOOK - SKIP]
    ok = np.isfinite(x)
    return float(np.prod(1 + x[ok]) - 1) if ok.sum() >= MIN_VALID else math.nan


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    mkt, _ = market_on(dates)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        return momentum(r[end - LOOK : end]) if end >= LOOK else math.nan

    return betaneutral.wrap(c, Idea10(score, grid(n=(10, 20))), dates, cash, mkt)


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT172, "momentum vs beta", idea, ALPHA172, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT172 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT172 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT172, "momentum vs beta", idea, ALPHA172, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
