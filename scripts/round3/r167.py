"""Round 167: closes above the day's midpoint, ranked against beta (docs/round167_plan.md), idea 257.

Round 10's long-short stock-futures book, scored by minus round 149's score (the mean over 21 share-file days of
ln(close / midpoint)), regressed each period on the stocks' 252-day betas; the residual is the score. Higher is bought.

Usage: python r167.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys

import betaneutral
import futbook
import r10
import r134
import r149
from r3common import ROOT, save
from r10 import Ctx10, Idea10
from r150 import market_on

OUT167 = ROOT / "results" / "round167"
N_TESTS167 = 257  # 256 tests to round 166, 1 idea here
ALPHA167 = 0.05 / N_TESTS167


def make_idea(c: Ctx10) -> Idea10:
    base = r149.make_idea(c)
    flipped = Idea10(lambda h, s, q: -base.score(h, s, q), base.grid)
    dates, cash = r134.load_cash(c)
    mkt, _ = market_on(dates)
    return betaneutral.wrap(c, flipped, dates, cash, mkt)


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT167, "midpoint vs beta", idea, ALPHA167, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT167 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT167 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT167, "midpoint vs beta", idea, ALPHA167, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
