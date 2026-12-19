"""Round 76: dear against cheap stock futures (docs/round76_plan.md), idea 150.

Usage: python r76.py fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import futbook
import longfo
import r10
from r3common import ROOT
from r10 import Here, Idea10, contract, grid, price
from r66 import FIT66

OUT76 = ROOT / "results" / "round76"
N_TESTS76 = 150
ALPHA76 = 0.05 / N_TESTS76


def dear(h: Here, sym: str, q: dict[str, Any]) -> float:
    return price(contract(h.c.fut[h.t].get(sym), h.expiry))


IDEA76 = Idea10(dear, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    if stage == "test" and not json.loads((OUT76 / "frozen.json").read_text())["dear"]:
        print("nothing frozen")
        return
    res = futbook.run(stage, OUT76, "dear", IDEA76, ALPHA76, c, FIT66, ps, moves)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
