"""Round 171: the four weak signals combined, ranked against beta (docs/round171_plan.md), idea 261.

Round 170's combined score, regressed each period on the stocks' 252-day betas; the residual is the score.

Usage: python r171.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys

import betaneutral
import futbook
import r10
import r134
import r170
from r3common import ROOT, save
from r10 import Ctx10, Idea10
from r150 import market_on

OUT171 = ROOT / "results" / "round171"
N_TESTS171 = 261  # 260 tests to round 170, 1 idea here
ALPHA171 = 0.05 / N_TESTS171


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    mkt, _ = market_on(dates)
    return betaneutral.wrap(c, r170.make_idea(c), dates, cash, mkt)


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT171, "combined vs beta", idea, ALPHA171, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT171 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT171 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT171, "combined vs beta", idea, ALPHA171, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
