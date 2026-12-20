"""Round 112: speculative call buying (docs/round112_plan.md), idea 199.

Round 10's long-short stock-futures book, selling the shares whose next-expiry option trading on each monthly expiry
day is most concentrated in calls at least 5% out of the money, and buying those where it is least.

Usage: python r112.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT
from r10 import Here, Idea10, _setup, grid

OUT112 = ROOT / "results" / "round112"
N_TESTS112 = 199  # 198 tests to round 111, 1 idea here
ALPHA112 = 0.05 / N_TESTS112
OTM, MIN_CONTRACTS = 1.05, 100


def otm_call_share(opts: np.ndarray, f: float) -> float:
    """Contracts in calls struck at least 5% above f over all contracts (rows: strike, call, close, traded, oi)."""
    total = float(opts[:, 3].sum())
    if total < MIN_CONTRACTS:
        return math.nan
    hot = opts[(opts[:, 1] == 1) & (opts[:, 0] >= OTM * f)]
    return float(hot[:, 3].sum()) / total


def score(h: Here, sym: str, q: dict[str, Any]) -> float:
    s, opts = _setup(h, sym), h.c.opt.get(h.t, {}).get(sym)
    if s is None or opts is None or not len(opts):
        return math.nan
    return -otm_call_share(opts, s[0])


IDEA112 = Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    if stage == "test":
        frozen = OUT112 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["calls"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT112, "calls", IDEA112, ALPHA112, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
