"""Round 117: news network degree (docs/round117_plan.md), idea 204.

Round 10's long-short stock-futures book, buying the shares linked to the most other F&O shares by GDELT articles in
the last whole calendar month (Hu and Härdle, arXiv 2108.05721). Data: the GDELT Project.

Usage: python r117.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
from r3common import ROOT
from r10 import Ctx10, Here, Idea10, grid
from r104 import PAIRS104, Monthly, load_pairs

OUT117 = ROOT / "results" / "round117"
N_TESTS117 = 204  # 203 tests to round 116, 1 idea here
ALPHA117 = 0.05 / N_TESTS117


def last_month(yyyymmdd: int) -> int:
    y, m = divmod(yyyymmdd // 100, 100)
    return (y * 100 + m - 1) if m > 1 else ((y - 1) * 100 + 12)


def degrees(pairs: dict[tuple[str, str], Monthly], ym: int) -> dict[str, tuple[int, int]]:
    """Share -> (distinct linked shares, articles in those links) in month ym."""
    links: dict[str, set[str]] = {}
    arts: dict[str, int] = {}
    for (a, b), by in pairs.items():
        c = by.get(ym, 0)
        if c > 0:
            for x, y in ((a, b), (b, a)):
                links.setdefault(x, set()).add(y)
                arts[x] = arts.get(x, 0) + c
    return {s: (len(v), arts[s]) for s, v in links.items()}


def make_idea(c: Ctx10, pairs: dict[tuple[str, str], Monthly]) -> Idea10:
    memo: dict[int, dict[str, tuple[int, int]]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        ym = last_month(int(c.days[h.t]))
        if ym not in memo:
            memo[ym] = degrees(pairs, ym)
        d = memo[ym].get(sym)
        return math.nan if d is None else d[0] + 1e-6 * math.log(d[1])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    names = json.loads((ROOT / "results" / "round97" / "name_map.json").read_text())["names"]
    idea = make_idea(c, load_pairs(PAIRS104.read_text().splitlines(), names))
    if stage == "test":
        frozen = OUT117 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["degree"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT117, "degree", idea, ALPHA117, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
