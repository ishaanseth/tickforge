"""Round 102: the slope of stock option volatility (docs/round102_plan.md), idea 189.

Round 10's long-short stock-futures book, scored on each monthly expiry day by the far month's at-the-money implied
volatility less the near month's, both from that day's closes.

Usage: python r102.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import pickle
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r12
from r3common import ROOT
from r7 import implied_vol
from r9 import DATA9, file_for
from r10 import Ctx10, Here, Idea10, Period10, contract, grid, price

OUT102 = ROOT / "results" / "round102"
CACHE102 = DATA9 / "far102.pkl"
N_TESTS102 = 189  # 188 tests to round 101, 1 idea here
ALPHA102 = 0.05 / N_TESTS102


def far_expiries(c: Ctx10, ps: list[Period10]) -> dict[int, int]:
    """Signal day index -> the monthly expiry after the period's own (yyyymmdd), where one exists in the data."""
    exp = [int(c.days[i]) for i in c.expiries]
    out = {}
    for p in ps:
        later = [e for e in exp if e > p.expiry]
        if later:
            out[p.signal] = later[0]
    return out


def load_far(c: Ctx10, ps: list[Period10]) -> dict[int, dict[str, np.ndarray]]:
    if CACHE102.exists():
        got: dict[int, dict[str, np.ndarray]] = pickle.loads(CACHE102.read_bytes())  # noqa: S301 - written here
        return got
    out = {}
    for t, far in far_expiries(c, ps).items():
        path = file_for(int(c.days[t]))
        out[t] = r12.read12(path, int(c.days[t]), far) if path is not None else {}
    CACHE102.write_bytes(pickle.dumps(out))
    return out


def straddle_iv(opts: np.ndarray | None, f: float, day: int, expiry: int) -> float:
    if not math.isfinite(f):
        return math.nan
    pair = r12.atm_pair(opts, f)
    if pair is None:
        return math.nan
    t = float(r10._days(np.array([float(expiry)]))[0] - r10._days(np.array([float(day)]))[0]) / 365.0
    if t <= 0:
        return math.nan
    return float(implied_vol(float(pair[0][2] + pair[1][2]), f, float(pair[0][0]), t))


def as12(opts: np.ndarray | None) -> np.ndarray | None:
    """Round 10's option rows [strike, call, close, traded, oi] in round 12's layout (settle column left at 0)."""
    if opts is None:
        return None
    z = np.zeros(len(opts))
    return np.column_stack([opts[:, 0], opts[:, 1], opts[:, 2], z, opts[:, 3], opts[:, 4]])


def make_idea(c: Ctx10, ps: list[Period10], far: dict[int, dict[str, np.ndarray]]) -> Idea10:
    fe = far_expiries(c, ps)
    by_signal = {p.signal: p for p in ps}

    def slope(h: Here, sym: str, q: dict[str, Any]) -> float:
        p = by_signal.get(h.t)
        if p is None or h.t not in fe:
            return math.nan
        day = int(c.days[h.t])
        rows = c.fut[h.t].get(sym)
        near = straddle_iv(as12(c.opt.get(h.t, {}).get(sym)), price(contract(rows, p.expiry)), day, p.expiry)
        farv = straddle_iv(far.get(h.t, {}).get(sym), price(contract(rows, fe[h.t])), day, fe[h.t])
        if not (math.isfinite(near) and math.isfinite(farv)) or near <= 0.01 or farv <= 0.01:
            return math.nan
        s = farv - near
        return s if q["side"] == "high" else -s

    return Idea10(slope, grid(side=("high", "low"), n=(10, 20)), ("side",))


def main(stage: str) -> None:
    c = r10.load10()
    ps = r10.periods10(c)
    idea = make_idea(c, ps, load_far(c, ps))
    if stage == "test":
        frozen = OUT102 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["slope"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT102, "slope", idea, ALPHA102, c, ps=ps)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
