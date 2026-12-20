"""Round 141: selling option-active stock futures in the expiry week (docs/round141_plan.md), idea 231.

Round 140's expiry-week book with the score reversed (chosen from round 140's fit and Hess 1982): the stocks with the
least option open interest against futures open interest are bought and the most sold, from 5 F&O days before each
monthly expiry to the expiry close.

Usage: python r141.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
import r140
from r3common import ROOT
from r10 import Here, Idea10, grid

OUT141 = ROOT / "results" / "round141"
N_TESTS141 = 231  # 230 tests to round 140, 1 idea here
ALPHA141 = 0.05 / N_TESTS141


def main(stage: str) -> None:
    if json.loads((r140.OUT140 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("round 140's data check failed")
    c = r10.load10()
    base = r140.make_idea(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = base.score(h, sym, q)
        return -v if math.isfinite(v) else math.nan

    idea = Idea10(score, grid(n=(10, 20)))
    ps = r140.expiry_weeks(c)
    res = futbook.run(stage, OUT141, "quiet_options", idea, ALPHA141, c, ps=ps, moves=r10.stock_moves(c, ps))
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
