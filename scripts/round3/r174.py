"""Round 174: reversal within return-based industries (docs/round174_plan.md), idea 264.

At each monthly expiry, stock-futures stocks are grouped by round 146's clustering of market-adjusted daily returns;
each stock is scored by minus its 21-day return less the mean of its group peers' (after Hameed and Mian 2015).
Higher is bought.

Usage: python r174.py check | fit | gross | test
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
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

OUT174 = ROOT / "results" / "round174"
N_TESTS174 = 264  # 263 tests to round 173, 1 idea here
ALPHA174 = 0.05 / N_TESTS174
CORR_DAYS, MIN_CORR_DAYS, GROUPS = 250, 200, 20
REV_DAYS, MIN_REV_DAYS, MIN_GROUP = 21, 15, 3


def reversal_scores(x: np.ndarray, syms: list[str]) -> dict[str, float]:
    """x: (stocks, CORR_DAYS) daily returns ending at the signal day. Minus the 21-day return less group peers'."""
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
    w = x[:, -REV_DAYS:]
    okm = np.isfinite(w)
    ret = np.where(okm.sum(axis=1) >= MIN_REV_DAYS, np.prod(1 + np.where(okm, w, 0.0), axis=1) - 1, np.nan)
    out = {}
    for g in np.unique(labels).tolist():
        idx = np.flatnonzero(labels == g)
        if len(idx) < MIN_GROUP:
            continue
        for i in idx.tolist():
            peers = [ret[j] for j in idx.tolist() if j != i and math.isfinite(ret[j])]
            if peers and math.isfinite(ret[i]):
                out[syms[i]] = -(float(ret[i]) - float(np.mean(peers)))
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
                cache[h.t] = reversal_scores(np.array([cash[s][end - CORR_DAYS : end] for s in syms]), syms)
        v = cache[h.t].get(sym)
        return math.nan if v is None else v

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT174, "industry_reversal", idea, ALPHA174, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT174 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT174 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT174, "industry_reversal", idea, ALPHA174, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
