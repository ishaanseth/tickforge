"""Round 108: dividend growth (docs/round108_plan.md), idea 195.

Round 10's long-short stock-futures book, scored at each monthly expiry by the last 365 days' dividends over the 365
days' before, from round 103's Yahoo files.

Usage: python r108.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
from r3common import ROOT
from r5common import to_date
from r10 import Ctx10, Here, Idea10, grid
from r103 import DATA103, parse

OUT108 = ROOT / "results" / "round108"
N_TESTS108 = 195  # 194 tests to round 107, 1 idea here
ALPHA108 = 0.05 / N_TESTS108


def growth(divs: list[tuple[int, float]], day: int) -> float:
    d0 = to_date(day)
    p = q = 0.0
    for x, a in divs:
        age = (d0 - to_date(x)).days
        if 0 <= age < 365:
            p += a
        elif 365 <= age < 730:
            q += a
    return p / q - 1.0 if q > 0 else math.nan


def make_idea(divs: dict[str, list[tuple[int, float]]], c: Ctx10) -> Idea10:
    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        d = divs.get(sym)
        return math.nan if d is None else growth(d, int(c.days[h.t]))

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    divs = {}
    for f in sorted(DATA103.glob("*.json")):
        got = parse(json.loads(f.read_text()))
        if got is not None:
            divs[f.stem] = got[2]
    idea = make_idea(divs, c)
    if stage == "test":
        frozen = OUT108 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["growth"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT108, "growth", idea, ALPHA108, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
