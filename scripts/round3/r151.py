"""Round 151: salience theory (docs/round151_plan.md), idea 241.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus Cosemans and Frehen's (2021) salience
measure: the covariance of each share's salience weights and its daily returns over the last 21 share-file days.
Higher is bought.

Usage: python r151.py check | fit | gross | test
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
from r10 import Ctx10, Here, Idea10, grid

OUT151 = ROOT / "results" / "round151"
N_TESTS151 = 241  # 240 tests to round 150, 1 idea here
ALPHA151 = 0.05 / N_TESTS151
WIN, MIN_VALID, THETA, DELTA = 21, 15, 0.1, 0.7


def salience_st(r: np.ndarray, m: np.ndarray) -> float:
    """r, m: the share's and the market's daily returns over the window, oldest first. Cosemans and Frehen's ST."""
    ok = np.isfinite(r) & np.isfinite(m)
    if len(r) < WIN or ok.sum() < MIN_VALID:
        return math.nan
    rr, mm = r[ok], m[ok]
    sig = np.abs(rr - mm) / (np.abs(rr) + np.abs(mm) + THETA)
    n = len(rr)
    order = sorted(range(n), key=lambda i: (-sig[i], -i))  # most salient first, later day first on ties
    rank = np.empty(n)
    for k, i in enumerate(order, start=1):
        rank[i] = k
    w = DELTA**rank
    w = w / w.mean()
    return float(np.mean((w - w.mean()) * (rr - rr.mean())))


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    panel = np.vstack(list(cash.values()))
    cnt = np.isfinite(panel).sum(axis=0)
    mkt = np.where(cnt > 0, np.nansum(panel, axis=0) / np.maximum(cnt, 1), np.nan)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        if end < WIN:
            return math.nan
        st = salience_st(r[end - WIN : end], mkt[end - WIN : end])
        return -st if math.isfinite(st) else math.nan

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT151, "salience", idea, ALPHA151, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT151 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT151 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT151, "salience", idea, ALPHA151, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
