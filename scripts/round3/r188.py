"""Round 188: a learned map from last month's daily returns (docs/round188_plan.md), idea 278.

Weights over the past month's 21 daily returns, sorted from largest to smallest, are learned point in time from
monthly cross-sectional regressions on round 8's universe (after Cakici et al. 2026), and used to score round 10's
stock futures at each monthly expiry. Higher is bought.

Usage: python r188.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from itertools import pairwise
from typing import Any

import futbook
import numpy as np
import r8
import r10
import r134
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT188 = ROOT / "results" / "round188"
N_TESTS188 = 278  # 277 tests to round 187, 1 idea here
ALPHA188 = 0.05 / N_TESTS188
DAYS, MIN_MONTHS, FIRST_TRAIN = 21, 36, 20080101


def clip(x: np.ndarray) -> np.ndarray:
    """Each column clipped at its 1st and 99th percentiles."""
    lo, hi = np.percentile(x, [1, 99], axis=0)
    out: np.ndarray = np.clip(x, lo, hi)
    return out


def features(r: np.ndarray) -> np.ndarray | None:
    """The last DAYS returns sorted from largest to smallest, or None unless all are finite."""
    if len(r) < DAYS or not np.isfinite(r[-DAYS:]).all():
        return None
    out: np.ndarray = np.sort(r[-DAYS:])[::-1]
    return out


def slopes(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """OLS slopes (no intercept term returned) of y on x with an intercept, after clipping."""
    a = np.column_stack([np.ones(len(x)), clip(x)])
    coef, *_ = np.linalg.lstsq(a, np.clip(y, *np.percentile(y, [1, 99])), rcond=None)
    out: np.ndarray = coef[1:]
    return out


def train() -> tuple[np.ndarray, np.ndarray]:
    """(date the target month ended, slopes) for every training month end."""
    p = r8.load()
    s = r8.signals(p)
    have = np.flatnonzero(p.have)
    ends, rows = [], []
    me = [int(t) for t in s.me]
    for t, t2 in pairwise(me):
        if int(p.dates[t]) < FIRST_TRAIN:
            continue
        days = have[have <= t][-DAYS:]
        el = s.elig.get(t, np.zeros(0, np.int64))
        if len(days) < DAYS or len(el) < 50:
            continue
        r = p.ret[np.ix_(days, el)].astype(np.float64)
        y = s.index[t2, el] / s.index[t, el] - 1.0
        ok = np.isfinite(r).all(axis=0) & np.isfinite(y)
        if ok.sum() < 50:
            continue
        x = np.sort(r[:, ok], axis=0)[::-1].T
        ends.append(int(p.dates[t2]))
        rows.append(slopes(x, y[ok]))
    return np.array(ends), np.array(rows)


def weights(ends: np.ndarray, rows: np.ndarray, day: int) -> np.ndarray | None:
    """Mean slopes of training months whose target ended on or before day; None with under MIN_MONTHS."""
    k = ends <= day
    if k.sum() < MIN_MONTHS:
        return None
    out: np.ndarray = rows[k].mean(axis=0)
    return out


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    ends, rows = train()

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        day = int(c.days[h.t])
        w = weights(ends, rows, day)
        if r is None or w is None:
            return math.nan
        end = int(np.searchsorted(dates, day, side="right"))
        f = features(r[:end])
        return float(f @ w) if f is not None else math.nan

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT188, "daily_map", idea, ALPHA188, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT188 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT188 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT188, "daily_map", idea, ALPHA188, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
