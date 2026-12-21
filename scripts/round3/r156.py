"""Round 156: shares that hold up when liquidity dries up (docs/round156_plan.md), idea 246.

Round 155's score reversed: the shares with the highest coefficient on the market illiquidity innovation are bought.

Usage: python r156.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
import r155
from r3common import ROOT
from r10 import Ctx10, Here, Idea10

OUT156 = ROOT / "results" / "round156"
N_TESTS156 = 246  # 245 tests to round 155, 1 idea here
ALPHA156 = 0.05 / N_TESTS156


def make_idea(c: Ctx10) -> Idea10:
    base = r155.make_idea(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        s = base.score(h, sym, q)
        return -s if math.isfinite(s) else math.nan

    return Idea10(score, base.grid)


def main(stage: str) -> None:
    if json.loads((r155.OUT155 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("round 155's data check failed, so nothing is fitted")
    c = r10.load10()
    res = futbook.run(stage, OUT156, "liquidity hold-up", make_idea(c), ALPHA156, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
