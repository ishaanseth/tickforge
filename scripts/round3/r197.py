"""Round 197: long-term winners against their return-based industry (docs/round197_plan.md), idea 287.

At each monthly expiry, stock-futures shares are grouped by round 146's clustering of market-adjusted daily returns
(as in round 174); each is scored by round 192's long-term return (share-file days 253 to 756 before the signal) less
the mean of its group peers'. Higher is bought.

Usage: python r197.py check | fit | gross | test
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
from r192 import long_run
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

OUT197 = ROOT / "results" / "round197"
N_TESTS197 = 287  # 286 tests to round 196, 1 idea here
ALPHA197 = 0.05 / N_TESTS197
CORR_DAYS, MIN_CORR_DAYS, GROUPS = 250, 200, 20
MIN_GROUP = 3


def industry_scores(x: np.ndarray, syms: list[str], lr: dict[str, float]) -> dict[str, float]:
    """x: (stocks, CORR_DAYS) daily returns ending at the signal day; lr: long-term returns. Each long-term return less
    the mean of its group peers'."""
    ok_rows = np.isfinite(x).sum(axis=1) >= MIN_CORR_DAYS
    x, syms = x[ok_rows], [s for s, k in zip(syms, ok_rows, strict=True) if k]
    if len(syms) < MIN_GROUP * 2:
        return {}
    adj = x - np.nanmean(x, axis=0, keepdims=True)
    ok = np.isfinite(adj)
    z = np.where(ok, adj, 0.0)
    okf = ok.astype(np.float64)
    n = okf @ okf.T
    sx, sxx, sxy = z @ okf.T, (z * z) @ okf.T, z @ z.T
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = sxy / n - (sx / n) * (sx.T / n)
        var = sxx / n - (sx / n) ** 2
        corr = cov / np.sqrt(var * var.T)
    corr = np.nan_to_num(corr, nan=0.0)
    np.fill_diagonal(corr, 1.0)
    dist = np.clip(1.0 - corr, 0.0, 2.0)
    dist = (dist + dist.T) / 2
    np.fill_diagonal(dist, 0.0)
    labels = fcluster(linkage(squareform(dist, checks=False), method="average"), GROUPS, criterion="maxclust")
    ret = np.array([lr.get(s, math.nan) for s in syms])
    out = {}
    for g in np.unique(labels).tolist():
        idx = np.flatnonzero(labels == g)
        if len(idx) < MIN_GROUP:
            continue
        for i in idx.tolist():
            peers = [ret[j] for j in idx.tolist() if j != i and math.isfinite(ret[j])]
            if peers and math.isfinite(ret[i]):
                out[syms[i]] = float(ret[i]) - float(np.mean(peers))
    return out


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    cache: dict[int, dict[str, float]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        if h.t not in cache:
            end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
            syms = sorted(s for s in c.fut[h.t] if s in cash)
            if end < CORR_DAYS or not syms:
                cache[h.t] = {}
            else:
                lr = {s: long_run(cash[s], end) for s in syms}
                cache[h.t] = industry_scores(np.array([cash[s][end - CORR_DAYS : end] for s in syms]), syms, lr)
        v = cache[h.t].get(sym)
        return math.nan if v is None else v

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT197, "industry_long_winners", idea, ALPHA197, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT197 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT197 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT197, "industry_long_winners", idea, ALPHA197, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
