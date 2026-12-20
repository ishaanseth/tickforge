"""Round 126: stocks on the edge of the market's network (docs/round126_plan.md), idea 216.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus the stock's average correlation of
daily returns with every other stock-futures stock over 250 days (Pozzi, Di Matteo and Aste 2013, arXiv 1306.0456).

Usage: python r126.py check | fit | gross | test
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
from r10 import Ctx10, Here, Idea10, grid

OUT126 = ROOT / "results" / "round126"
N_TESTS126 = 216  # 215 tests to round 125, 1 idea here
ALPHA126 = 0.05 / N_TESTS126
WINDOW, MIN_DAYS = 250, 200


def strength(rets: dict[str, np.ndarray]) -> dict[str, float]:
    """Each stock's average pairwise correlation with the others, each pair over the days both have."""
    syms = sorted(s for s, x in rets.items() if int(np.isfinite(x).sum()) >= MIN_DAYS)
    if len(syms) < 3:
        return {}
    x = np.array([rets[s] for s in syms], dtype=np.float64)
    ok = np.isfinite(x)
    z = np.where(ok, x, 0.0)
    n = ok.astype(np.float64) @ ok.T.astype(np.float64)  # days both have
    sx = z @ ok.T.astype(np.float64)  # sum of i's returns on days j has one
    sxx = (z * z) @ ok.T.astype(np.float64)
    sxy = z @ z.T
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = sxy / n - (sx / n) * (sx.T / n)
        var_i = sxx / n - (sx / n) ** 2
        corr = cov / np.sqrt(var_i * var_i.T)
    np.fill_diagonal(corr, np.nan)
    corr[n < MIN_DAYS] = np.nan
    avg = np.nanmean(corr, axis=1)
    return {s: float(a) for s, a in zip(syms, avg, strict=True) if math.isfinite(a)}


def make_idea(c: Ctx10) -> Idea10:
    cache: dict[int, dict[str, float]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        if h.t not in cache:
            lo = h.t + 1 - WINDOW
            if lo < 0:
                cache[h.t] = {}
            else:
                rets = {s: c.cash[s][lo : h.t + 1] for s in c.fut[h.t] if s in c.cash}
                cache[h.t] = strength(rets)
        v = cache[h.t].get(sym)
        return math.nan if v is None else -v

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "test":
        frozen = OUT126 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["periphery"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT126, "periphery", idea, ALPHA126, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
