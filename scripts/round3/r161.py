"""Round 161: drift after the biggest trading day (docs/round161_plan.md), idea 251.

Round 8's book (the 200 most traded NSE shares, the top N bought each month end against a short in Nifty, round 8's
costs) scored by the 3-day return less the Nifty's around each share's day of largest abnormal trading in the last 63
days (at least 3 times usual), fitted on 2010 to 2020 and tested once on January 2021 to November 2026.

Usage: python r161.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r8
from pit import judge
from r3common import ROOT, Point, qualifies, save, summarise
from r8 import Panel, Signals, beyond8, book8, grid, pick

OUT161 = ROOT / "results" / "round161"
N_TESTS161 = 251  # 250 tests to round 160, 1 idea here
ALPHA161 = 0.05 / N_TESTS161
FIT161 = (20100101, 20201231)
TEST161 = (20210101, 20261130)
GRID161: list[Point] = grid(n=(20, 40))


WINDOW, BASE, MIN_BASE, MIN_RATIO = 63, 60, 40, 3.0


def event_score(r: np.ndarray, v: np.ndarray, m: np.ndarray) -> float:
    """r, v, m: the share's returns, rupees traded and the Nifty's returns over the last WINDOW + BASE + 1 days,
    oldest first. The 3-day return less the Nifty's around the day of largest abnormal trading in the last WINDOW
    days, if that abnormal trading is at least MIN_RATIO; NaN otherwise."""
    n = len(r)
    if n < WINDOW + BASE + 1:
        return float("nan")
    best, at = 0.0, -1
    for e in range(n - WINDOW, n - 1):  # e + 1 must be no later than the last day
        base = v[e - BASE : e]
        base = base[base > 0]
        if len(base) < MIN_BASE or not v[e] > 0:
            continue
        ratio = float(v[e] / np.median(base))
        if ratio > best:
            best, at = ratio, e
    if at < 0 or best < MIN_RATIO:
        return float("nan")
    x = r[at - 1 : at + 2] - m[at - 1 : at + 2]
    return float(x.sum()) if np.isfinite(x).all() else float("nan")


def scores(p: Panel, s: Signals, t: int) -> np.ndarray:
    """The event score at month end t for the eligible shares (NaN elsewhere)."""
    out = np.full(len(p.isin), np.nan)
    days = np.flatnonzero(p.have[: t + 1])[-(WINDOW + BASE + 1) :]
    if len(days) < WINDOW + BASE + 1:
        return out
    el = s.elig.get(int(t), np.zeros(0, np.int64))
    r, v = p.ret[np.ix_(days, el)].astype(np.float64), p.value[np.ix_(days, el)].astype(np.float64)
    m = p.nifty_rc[days].astype(np.float64)
    for col, j in enumerate(el.tolist()):
        out[j] = event_score(r[:, col], v[:, col], m)
    return out


def all_scores(p: Panel, s: Signals) -> dict[int, np.ndarray]:
    return {int(t): scores(p, s, int(t)) for t in s.me}


def picks161(s: Signals, sc: dict[int, np.ndarray], n: int) -> dict[int, np.ndarray]:
    out = {}
    for t in s.me:
        el = s.elig[int(t)]
        if len(el) and int(np.isfinite(sc[int(t)][el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc[int(t)], el, n)
    return out


def main(stage: str) -> None:
    OUT161.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    sc = all_scores(p, s)
    if stage == "check":
        ym = p.dates[s.me] // 100
        ends = [int(t) for k, t in enumerate(s.me) if FIT161[0] // 100 <= ym[k] <= FIT161[1] // 100]
        counts = [int(np.isfinite(sc[t][s.elig[t]]).sum()) for t in ends]
        share = sum(1 for c in counts if c >= 80) / len(counts)
        res = {"fit_month_ends": len(ends), "median_scored": float(np.median(counts)), "min_scored": min(counts),
               "share_80_or_more": share, "passes_plan_check": bool(share >= 0.9)}  # fmt: skip
        save(OUT161 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT161 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        panel = replace(p, cost_scale=0.0) if stage == "gross" else p
        rows: list[dict[str, Any]] = []
        for q in GRID161:
            bk = book8(panel, picks161(s, sc, int(q["n"])))
            ms, x, b = beyond8(panel, bk.ret, *FIT161)
            st = summarise(ms, x)
            rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st),
                         "monthly": [[int(a), float(v)] for a, v in zip(ms, x, strict=True)]})  # fmt: skip
            print(stage, q, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                  round(b, 3), round(bk.turnover, 2))  # fmt: skip
        if stage == "gross":
            save(OUT161 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT161 / "fit.json", {"grid": rows})
        save(OUT161 / "frozen.json", {"event_drift": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT161 / "frozen.json").read_text())["event_drift"]
        if rule is None:
            raise SystemExit("nothing frozen")
        chosen = picks161(s, sc, int(rule["n"]))
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            bk = book8(replace(p, cost_scale=scale), chosen)
            ms, xs[scale], _ = beyond8(p, bk.ret, *TEST161, beta)
        out: dict[str, Any] = {"rule": {"n": rule["n"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA161),
                               "double_costs": summarise(ms, xs[2.0]),
                               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT161 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
