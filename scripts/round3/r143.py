"""Round 143: option-quiet against option-active stock futures, held all month (docs/round143_plan.md), idea 233.

Round 10's monthly book scored at each expiry E by minus round 142's option activity (option over futures open
interest in contracts expiring after E). Chosen from rounds 140 to 142's fits.

Usage: python r143.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
import r142
from r3common import ROOT
from r10 import Here, Idea10, grid

OUT143 = ROOT / "results" / "round143"
N_TESTS143 = 233  # 232 tests to round 142, 1 idea here
ALPHA143 = 0.05 / N_TESTS143


def main(stage: str) -> None:
    if json.loads((r142.OUT142 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("round 142's data check failed")
    c = r10.load10()
    base = r142.make_idea(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = base.score(h, sym, q)
        return -v if math.isfinite(v) else math.nan

    idea = Idea10(score, grid(n=(10, 20)))
    res = futbook.run(stage, OUT143, "quiet_month", idea, ALPHA143, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
