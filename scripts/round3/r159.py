"""Round 159: slow reaction to the rupee (docs/round159_plan.md), idea 249.

Round 10's long-short stock-futures book, scored at each monthly expiry by the share's coefficient on daily
dollar-rupee moves (over 252 share-file days, with the Nifty) times the rupee's move over the last 21 days (after
Bartov and Bodnar 1994). Higher is bought.

Usage: python r159.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r134
from r3common import ROOT, save
from r5common import read
from r10 import Ctx10, Here, Idea10, grid
from r150 import market_on

OUT159 = ROOT / "results" / "round159"
N_TESTS159 = 249  # 248 tests to round 158, 1 idea here
ALPHA159 = 0.05 / N_TESTS159
WIN, MIN_VALID, MOVE = 252, 200, 21


def rupee_moves(dates: np.ndarray, fx_days: np.ndarray, fx: np.ndarray) -> np.ndarray:
    """Per share-file day, the log change in the latest dollar-rupee close dated strictly before it (NaN if unknown)."""
    ok = np.isfinite(fx) & (fx > 0)
    fd, fc = fx_days[ok], fx[ok]
    k = np.searchsorted(fd, dates, side="left") - 1  # the last Yahoo date before each day
    lvl = np.where(k >= 0, np.log(fc[np.maximum(k, 0)]), np.nan)
    x = np.full(len(dates), np.nan)
    x[1:] = lvl[1:] - lvl[:-1]
    return x


def fx_beta(r: np.ndarray, m: np.ndarray, x: np.ndarray) -> float:
    """The coefficient on x of r on (1, m, x); NaN with under MIN_VALID usable days."""
    ok = np.isfinite(r) & np.isfinite(m) & np.isfinite(x)
    if ok.sum() < MIN_VALID:
        return math.nan
    a = np.column_stack([np.ones(int(ok.sum())), m[ok], x[ok]])
    coef, _, rank, _ = np.linalg.lstsq(a, r[ok], rcond=None)
    return float(coef[2]) if rank == 3 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    mkt, _ = market_on(dates)
    fd, _, fc = read("usdinr", ROOT / "data" / "india6")
    x = rupee_moves(dates, fd, fc)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        if end < WIN:
            return math.nan
        b = fx_beta(r[end - WIN : end], mkt[end - WIN : end], x[end - WIN : end])
        move = x[end - MOVE : end]
        if not math.isfinite(b):
            return math.nan
        return b * float(np.nansum(move))

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT159, "rupee reaction", idea, ALPHA159, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT159 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT159 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT159, "rupee reaction", idea, ALPHA159, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
