"""Round 155: liquidity risk (docs/round155_plan.md), idea 245.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus the share's coefficient on the daily
innovation in market illiquidity (the log change in the median Amihud ratio of stock-futures shares), in a regression
of its daily returns on the Nifty's return and that innovation over the last 252 share-file days (Acharya and
Pedersen 2005). Higher is bought.

Usage: python r155.py check | fit | gross | test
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
from r150 import market_on

OUT155 = ROOT / "results" / "round155"
N_TESTS155 = 245  # 244 tests to round 154, 1 idea here
ALPHA155 = 0.05 / N_TESTS155
WIN, MIN_VALID, MIN_SHARES = 252, 200, 50


def illiquidity_innovation(ret: np.ndarray, value: np.ndarray) -> np.ndarray:
    """ret, value: (day, share) returns and rupees traded. Daily change in log median Amihud ratio (NaN if unknown)."""
    ok = np.isfinite(ret) & np.isfinite(value) & (np.nan_to_num(value) > 0)
    amihud = np.where(ok, np.abs(np.where(ok, ret, 0.0)) / np.where(ok, value, 1.0) * 1e7, np.nan)
    level = np.full(len(ret), np.nan)
    for i in range(len(ret)):
        row = amihud[i][np.isfinite(amihud[i])]
        if len(row) >= MIN_SHARES:
            med = float(np.median(row))
            level[i] = math.log(med) if med > 0 else math.nan
    u = np.full(len(ret), np.nan)
    u[1:] = level[1:] - level[:-1]
    return u


def u_beta(r: np.ndarray, m: np.ndarray, u: np.ndarray) -> float:
    """The coefficient on u of r on (1, m, u); NaN with under MIN_VALID usable days."""
    ok = np.isfinite(r) & np.isfinite(m) & np.isfinite(u)
    if ok.sum() < MIN_VALID:
        return math.nan
    x = np.column_stack([np.ones(int(ok.sum())), m[ok], u[ok]])
    coef, _, rank, _ = np.linalg.lstsq(x, r[ok], rcond=None)
    return float(coef[2]) if rank == 3 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    tdays, trades = r132.load_trades({s for day in c.fut for s in day})
    syms = sorted(set(cash) & set(trades))
    pos = np.searchsorted(tdays, dates)
    found = (pos < len(tdays)) & (tdays[np.minimum(pos, len(tdays) - 1)] == dates)
    value = np.full((len(dates), len(syms)), np.nan)
    for j, s in enumerate(syms):
        value[found, j] = trades[s][pos[found], 0]
    ret = np.column_stack([cash[s] for s in syms])
    u = illiquidity_innovation(ret, value)
    mkt, _ = market_on(dates)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        if end < WIN:
            return math.nan
        b = u_beta(r[end - WIN : end], mkt[end - WIN : end], u[end - WIN : end])
        return -b if math.isfinite(b) else math.nan

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT155, "liquidity risk", idea, ALPHA155, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT155 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT155 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT155, "liquidity risk", idea, ALPHA155, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
