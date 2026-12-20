"""Round 133: the trend factor (docs/round133_plan.md), idea 223.

Round 10's long-short stock-futures book, scored at each monthly expiry by Han, Zhou and Zhu's (2016) trend forecast:
eleven moving averages of the share's price (3 to 1,000 days) over today's price, weighted by the average slopes of
the last twelve months' cross-sectional regressions of share returns on the same ratios. Higher is bought.

Usage: python r133.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import pickle
import sys
from typing import Any

import futbook
import numpy as np
import r8
import r10
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT133 = ROOT / "results" / "round133"
DIR133 = ROOT / "data" / "india" / "r133"
N_TESTS133 = 223  # 222 tests to round 132, 1 idea here
ALPHA133 = 0.05 / N_TESTS133
LAGS = (3, 5, 10, 20, 50, 100, 200, 400, 600, 800, 1000)
MIN_VALID = 900
SPANS, MIN_SPANS, MIN_SHARES = 12, 10, 50


def price_index(r: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Chained price index (1 before the first day) and the valid-day flags of a daily return series."""
    ok = np.isfinite(r)
    return np.cumprod(1.0 + np.where(ok, r, 0.0)), ok


def ratios(p: np.ndarray, ok: np.ndarray, e: int) -> np.ndarray | None:
    """The eleven A_L at day e (moving average of valid days over price at e), or None if the plan's minimums fail."""
    if e + 1 < LAGS[-1] or not ok[e] or int(ok[e + 1 - LAGS[-1] : e + 1].sum()) < MIN_VALID:
        return None
    out = np.empty(len(LAGS))
    for k, lag in enumerate(LAGS):
        w, v = p[e + 1 - lag : e + 1], ok[e + 1 - lag : e + 1]
        if not v.any():
            return None
        out[k] = float(w[v].mean()) / float(p[e])
    return out


def slopes(a: np.ndarray, y: np.ndarray) -> np.ndarray | None:
    """OLS slopes (constant dropped) of y on the columns of a; None with fewer than MIN_SHARES rows."""
    if len(y) < MIN_SHARES:
        return None
    x = np.c_[np.ones(len(y)), a]
    b, *_ = np.linalg.lstsq(x, y, rcond=None)
    out: np.ndarray = b[1:]
    return out


def forecasts(at: dict[int, dict[str, np.ndarray]], rets: dict[int, dict[str, float]], exps: list[int],
              k: int) -> dict[str, float]:  # fmt: skip
    """Scores at expiry exps[k]: today's ratios times the average slopes of the SPANS spans ending at exps[k]."""
    bs = []
    for j in range(max(k - SPANS, 0), k):
        a0, r1 = at.get(exps[j], {}), rets.get(exps[j], {})
        syms = sorted(s for s in a0 if s in r1)
        if not syms:
            continue
        b = slopes(np.array([a0[s] for s in syms]), np.array([r1[s] for s in syms]))
        if b is not None:
            bs.append(b)
    if len(bs) < MIN_SPANS:
        return {}
    beta = np.mean(bs, axis=0)
    return {s: float(v @ beta) for s, v in at.get(exps[k], {}).items()}


def build(c: Ctx10) -> dict[int, dict[str, float]]:
    """yyyymmdd of each round-8 expiry -> symbol -> score."""
    cache = DIR133 / "scores133.pkl"
    if cache.exists():
        out: dict[int, dict[str, float]] = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script
        return out
    DIR133.mkdir(parents=True, exist_ok=True)
    panel = r8.load()
    fno = {s for day in c.fut for s in day}
    old = getattr(r10, "DATA9")  # noqa: B009 - r10 imports it from r9 without re-exporting it
    setattr(r10, "DATA9", DIR133)  # noqa: B010 - round 10's matcher keeps its cache here, on round 8's calendar
    try:
        cash = r10.cash_by_symbol(panel.dates, fno)
    finally:
        setattr(r10, "DATA9", old)  # noqa: B010
    exps = [int(i) for i in panel.expiry.tolist()]
    px = {s: price_index(r) for s, r in cash.items()}
    at: dict[int, dict[str, np.ndarray]] = {}
    rets: dict[int, dict[str, float]] = {}
    for k, e in enumerate(exps):
        at[e] = {}
        for s, (p, ok) in px.items():
            a = ratios(p, ok, e)
            if a is not None:
                at[e][s] = a
        if k + 1 < len(exps):
            nxt = exps[k + 1]
            rets[e] = {s: float(p[nxt] / p[e] - 1.0) for s, (p, ok) in px.items() if ok[e] and ok[nxt]}
    out = {int(panel.dates[e]): forecasts(at, rets, exps, k) for k, e in enumerate(exps)}
    cache.write_bytes(pickle.dumps(out))
    return out


def make_idea(c: Ctx10) -> Idea10:
    sc = build(c)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = sc.get(int(c.days[h.t]), {}).get(sym)
        return math.nan if v is None else v

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT133, "trend_factor", idea, ALPHA133, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT133 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT133 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT133, "trend_factor", idea, ALPHA133, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
