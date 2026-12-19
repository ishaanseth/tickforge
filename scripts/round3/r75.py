"""Round 75: futures churn and news-day drift on stock futures, fitted on 2010 to 2020 (docs/round75_plan.md),
ideas 148 and 149.

Usage: python r75.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import longfo
import numpy as np
import r10
from r3common import ROOT
from r10 import Here, Idea10, grid
from r66 import FIT66

OUT75 = ROOT / "results" / "round75"
N_TESTS75 = 149
ALPHA75 = 0.05 / N_TESTS75
MONTH, BEFORE = 21, 50
MIN_SHARE = 0.8


def _fut(h: Here, sym: str, i: int) -> tuple[float, float] | None:
    f = h.c.fut[i].get(sym)
    return None if f is None else (float(f[:, 3].sum()), float(f[:, 4].sum()))


def low_churn(h: Here, sym: str, q: dict[str, Any]) -> float:
    if h.t - MONTH + 1 < 0:
        return math.nan
    got = [v for i in range(h.t - MONTH + 1, h.t + 1) if (v := _fut(h, sym, i)) is not None]
    if len(got) < MIN_SHARE * MONTH:
        return math.nan
    oi = float(np.mean([g[1] for g in got]))
    return -sum(g[0] for g in got) / oi if oi > 0 else math.nan


def news_drift(h: Here, sym: str, q: dict[str, Any]) -> float:
    cash = h.c.cash.get(sym)
    lo = h.t - MONTH - BEFORE + 1
    if cash is None or lo < 1:
        return math.nan
    base = [v[0] for i in range(lo, h.t - MONTH + 1) if (v := _fut(h, sym, i)) is not None]
    recent = [(i, v[0]) for i in range(h.t - MONTH + 1, h.t + 1) if (v := _fut(h, sym, i)) is not None]
    if len(base) < MIN_SHARE * BEFORE or len(recent) < MIN_SHARE * MONTH:
        return math.nan
    usual = float(np.mean(base))
    news = [i for i, v in recent if usual > 0 and v > 2.0 * usual and math.isfinite(cash[i])]
    return float(sum(cash[i] for i in news)) if news else math.nan


IDEAS75: dict[str, Idea10] = {
    "low_churn": Idea10(low_churn, grid(n=(10, 20))),
    "news_drift": Idea10(news_drift, grid(n=(10, 20))),
}


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    for name, idea in IDEAS75.items():
        if stage == "test" and not json.loads((OUT75 / name / "frozen.json").read_text())[name]:
            print(name, "nothing frozen")
            continue
        res = futbook.run(stage, OUT75 / name, name, idea, ALPHA75, c, FIT66, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:1500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
