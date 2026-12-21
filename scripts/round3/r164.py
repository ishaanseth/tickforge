"""Round 164: buying shares with no day of heavy trading (docs/round164_plan.md), idea 254.

Round 8's book (the 200 most traded NSE shares, the top N bought each month end against a short in Nifty, round 8's
costs) scored by minus the largest abnormal trading day in the last 63 share-file days, fitted on 2010 to 2020 and
tested once on January 2021 to November 2026.

Usage: python r164.py check | fit | gross | baseline | test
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
from r163 import BASE, WINDOW, max_abnormal

OUT164 = ROOT / "results" / "round164"
N_TESTS164 = 254  # 253 tests to round 163, 1 idea here
ALPHA164 = 0.05 / N_TESTS164
FIT164 = (20100101, 20201231)
TEST164 = (20210101, 20261130)
GRID164: list[Point] = grid(n=(20, 40))


def scores(p: Panel, s: Signals, t: int) -> np.ndarray:
    """Minus round 163's largest abnormal trading day at month end t, for the eligible shares (NaN elsewhere)."""
    out = np.full(len(p.isin), np.nan)
    days = np.flatnonzero(p.have[: t + 1])[-(WINDOW + BASE) :]
    if len(days) < WINDOW + BASE:
        return out
    el = s.elig.get(int(t), np.zeros(0, np.int64))
    v = p.value[np.ix_(days, el)].astype(np.float64)
    for col, j in enumerate(el.tolist()):
        out[j] = -max_abnormal(v[:, col])
    return out


def all_scores(p: Panel, s: Signals) -> dict[int, np.ndarray]:
    return {int(t): scores(p, s, int(t)) for t in s.me}


def picks164(s: Signals, sc: dict[int, np.ndarray], n: int) -> dict[int, np.ndarray]:
    out = {}
    for t in s.me:
        el = s.elig[int(t)]
        if len(el) and int(np.isfinite(sc[int(t)][el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc[int(t)], el, n)
    return out


def main(stage: str) -> None:
    OUT164.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    sc = all_scores(p, s)
    if stage == "check":
        ym = p.dates[s.me] // 100
        ends = [int(t) for k, t in enumerate(s.me) if FIT164[0] // 100 <= ym[k] <= FIT164[1] // 100]
        counts = [int(np.isfinite(sc[t][s.elig[t]]).sum()) for t in ends]
        share = sum(1 for c in counts if c >= 80) / len(counts)
        res = {"fit_month_ends": len(ends), "median_scored": float(np.median(counts)), "min_scored": min(counts),
               "share_80_or_more": share, "passes_plan_check": bool(share >= 0.9)}  # fmt: skip
        save(OUT164 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT164 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage == "baseline":  # every eligible share in equal weights, the fit years only; a description
        every = {int(t): s.elig[int(t)] for t in s.me if len(s.elig[int(t)])}
        base: dict[str, Any] = {}
        for label, scale in (("net", 1.0), ("gross", 0.0)):
            bk = book8(replace(p, cost_scale=scale), every)
            ms, x, b = beyond8(p, bk.ret, *FIT164)
            base[label] = {**{k: v for k, v in summarise(ms, x).items()}, "beta": b}
        save(OUT164 / "baseline.json", base)
        print({k: (round(v["ann_return"], 4), round(v["t_nw"], 2)) for k, v in base.items()})
        return
    if stage in ("fit", "gross"):
        panel = replace(p, cost_scale=0.0) if stage == "gross" else p
        rows: list[dict[str, Any]] = []
        for q in GRID164:
            bk = book8(panel, picks164(s, sc, int(q["n"])))
            ms, x, b = beyond8(panel, bk.ret, *FIT164)
            st = summarise(ms, x)
            rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st),
                         "monthly": [[int(a), float(v)] for a, v in zip(ms, x, strict=True)]})  # fmt: skip
            print(stage, q, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                  round(b, 3), round(bk.turnover, 2))  # fmt: skip
        if stage == "gross":
            save(OUT164 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT164 / "fit.json", {"grid": rows})
        save(OUT164 / "frozen.json", {"calm": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT164 / "frozen.json").read_text())["calm"]
        if rule is None:
            raise SystemExit("nothing frozen")
        chosen = picks164(s, sc, int(rule["n"]))
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            bk = book8(replace(p, cost_scale=scale), chosen)
            ms, xs[scale], _ = beyond8(p, bk.ret, *TEST164, beta)
        out: dict[str, Any] = {"rule": {"n": rule["n"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA164),
                               "double_costs": summarise(ms, xs[2.0]),
                               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT164 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
