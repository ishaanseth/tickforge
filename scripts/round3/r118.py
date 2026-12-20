"""Round 118: fading joint news coverage (docs/round118_plan.md), idea 205.

Round 117's news-network degree with the sign reversed: buy the shares linked to the fewest other F&O shares in the
last whole month's GDELT news, sell those linked to the most (Guo, Peng and Tao, arXiv 1703.02715). Data: the GDELT
Project.

Usage: python r118.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
from r3common import ROOT
from r10 import Here, Idea10, grid
from r104 import PAIRS104, load_pairs
from r117 import make_idea as degree_idea

OUT118 = ROOT / "results" / "round118"
N_TESTS118 = 205  # 204 tests to round 117, 1 idea here
ALPHA118 = 0.05 / N_TESTS118


def main(stage: str) -> None:
    c = r10.load10()
    names = json.loads((ROOT / "results" / "round97" / "name_map.json").read_text())["names"]
    base = degree_idea(c, load_pairs(PAIRS104.read_text().splitlines(), names))

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        x = base.score(h, sym, q)
        return math.nan if math.isnan(x) else -x

    idea = Idea10(score, grid(n=(10, 20)))
    if stage == "test":
        frozen = OUT118 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["fade"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT118, "fade", idea, ALPHA118, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
