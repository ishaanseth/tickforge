"""Round 67: put skew and futures carry on stock futures, fitted on 2010 to 2020 (docs/round67_plan.md), ideas 133
and 134.

Usage: python r67.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import futbook
import longfo
import numpy as np
import r10
from r3common import ROOT, save
from r10 import Ctx10, Idea10, calendar_spread, grid, skew
from r66 import FIT66

OUT67 = ROOT / "results" / "round67"
N_TESTS67 = 134
ALPHA67 = 0.05 / N_TESTS67

IDEAS67: dict[str, Idea10] = {
    "skew": Idea10(skew, grid(n=(10, 20))),
    "carry": Idea10(calendar_spread, grid(side=("low",), n=(10, 20)), ("side",)),
}


def check(c: Ctx10) -> dict[str, Any]:
    ps = [p for p in r10.periods10(c) if FIT66[0] <= p.month <= FIT66[1]]
    out: dict[str, Any] = {}
    for name, idea in IDEAS67.items():
        by_year: dict[int, list[int]] = {}
        for p in ps:
            by_year.setdefault(p.month // 100, []).append(len(r10.scores(c, p, idea, idea.grid[0])))
        out[name] = {str(y): float(np.median(v)) for y, v in sorted(by_year.items())}
    out["thin_years"] = {k: [y for y, m in v.items() if m < 40] for k, v in out.items()}
    return out


def main(stage: str) -> None:
    c = longfo.load_long()
    if stage == "check":
        res = check(c)
        OUT67.mkdir(parents=True, exist_ok=True)
        save(OUT67 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS67.items():
        frozen = OUT67 / name / "frozen.json"
        if stage == "test" and not json.loads(frozen.read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT67 / name, name, idea, ALPHA67, c, FIT66, ps, moves)
        print(name, json.dumps({k: v for k, v in res.items() if k != "monthly"})[:1500])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
