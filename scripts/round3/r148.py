"""Round 148: continuing overreaction (docs/round148_plan.md), idea 238.

Round 10's long-short stock-futures book, scored at each monthly expiry by Byun, Lim and Yun's (2016) continuing
overreaction: the signs of the last 12 21-day blocks' returns, weighted by the blocks' rupees traded over their mean
and by recency. Higher is bought.

Usage: python r148.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r132
import r134
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT148 = ROOT / "results" / "round148"
N_TESTS148 = 238  # 237 tests to round 147, 1 idea here
ALPHA148 = 0.05 / N_TESTS148
BLOCKS, BLOCK_DAYS, MIN_BLOCK = 12, 21, 15


def overreaction(ret: list[float], vol: list[float]) -> float:
    """ret, vol: the 12 blocks' returns and rupees traded, latest first. Weighted sign-volume score."""
    if len(ret) != BLOCKS or not all(math.isfinite(x) for x in ret + vol) or min(vol) <= 0:
        return math.nan
    mean_v = sum(vol) / BLOCKS
    w = [BLOCKS + 1 - j for j in range(1, BLOCKS + 1)]
    return sum(wj * math.copysign(1.0, r) * v / mean_v for wj, r, v in zip(w, ret, vol, strict=True)) / sum(w)


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    tdays, trades = r132.load_trades({s for day in c.fut for s in day})

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r, tv = cash.get(sym), trades.get(sym)
        if r is None or tv is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        if end < BLOCKS * BLOCK_DAYS:
            return math.nan
        rets, vols = [], []
        for j in range(BLOCKS):
            hi, lo = end - j * BLOCK_DAYS, end - (j + 1) * BLOCK_DAYS
            x = r[lo:hi]
            d0, d1 = int(dates[lo]), int(dates[hi - 1])
            a, b = int(np.searchsorted(tdays, d0, side="left")), int(np.searchsorted(tdays, d1, side="right"))
            v = tv[a:b, 0]
            ok = np.isfinite(x)
            if ok.sum() < MIN_BLOCK or np.isfinite(v).sum() < MIN_BLOCK:
                return math.nan
            rets.append(float(np.prod(1 + x[ok]) - 1))
            vols.append(float(np.nansum(v)))
        return overreaction(rets, vols)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT148, "overreaction", idea, ALPHA148, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT148 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT148 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT148, "overreaction", idea, ALPHA148, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
