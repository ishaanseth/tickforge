"""Round 25: buy the shares that lagged their usual companions, sell the ones that ran ahead (docs/round25_plan.md).

Round 10's monthly long-short book of stock futures. Each share's companions are the PEERS other futures shares whose
daily share returns moved most like its own over the BASE_DAYS before the last WINDOW days; the score is the
companions' average return over the last WINDOW days less the share's own (Chen, Chen, Chen & Li 2019).

Usage: python r25.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
from r3common import ROOT, Point, excess_over_market, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT25 = ROOT / "results" / "round25"
N_TESTS25 = 89  # 88 tests in rounds 1 to 24 and the fund test, 1 idea here
ALPHA25 = 0.05 / N_TESTS25
WINDOW = 20
BASE_DAYS = 120
PEERS = 20
PRICED = 0.8


def peer_gaps(cash: dict[str, np.ndarray], syms: list[str], t: int) -> dict[str, float]:
    """Companions' return over the WINDOW days ending on day t less each share's own, for every share that has
    PEERS companions. Days a share had no price count as no move."""
    lo = t + 1 - WINDOW - BASE_DAYS
    names = [s for s in syms if s in cash]
    if lo < 0 or len(names) < 2:
        return {}
    base = np.array([cash[s][lo : t + 1 - WINDOW] for s in names], dtype=float)
    recent = np.array([cash[s][t + 1 - WINDOW : t + 1] for s in names], dtype=float)
    ok = np.isfinite(base)
    both = ok.astype(float) @ ok.T.astype(float)
    mean = np.where(ok, base, 0.0).sum(axis=1) / np.maximum(ok.sum(axis=1), 1)
    x = np.where(ok, base - mean[:, None], 0.0)
    sd = np.sqrt((x * x).sum(axis=1))
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = (x @ x.T) / np.outer(sd, sd)
    usable = (both >= PRICED * BASE_DAYS) & np.isfinite(corr)
    np.fill_diagonal(usable, False)
    rec_ok = np.isfinite(recent).sum(axis=1) >= PRICED * WINDOW
    rec = np.prod(1.0 + np.nan_to_num(recent), axis=1) - 1.0
    out = {}
    for i, s in enumerate(names):
        if not rec_ok[i]:
            continue
        cand = np.flatnonzero(usable[i] & rec_ok)
        if len(cand) < PEERS:
            continue
        order = sorted(cand.tolist(), key=lambda j: (-corr[i, j], names[j]))[:PEERS]
        out[s] = float(rec[order].mean() - rec[i])
    return out


def make_idea(cash: dict[str, np.ndarray]) -> Idea10:
    memo: dict[int, dict[str, float]] = {}

    def peer_gap(h: Here, sym: str, q: Point) -> float:
        if h.t not in memo:
            memo.clear()
            memo[h.t] = peer_gaps(cash, sorted(h.c.fut[h.t]), h.t)
        return memo[h.t].get(sym, math.nan)

    return Idea10(peer_gap, grid(n=(10, 20)))


def check25(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10]) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    idea = ideas["peer_gap"]
    counts = [sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def main(stage: str) -> None:
    OUT25.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    ideas = {"peer_gap": make_idea(c.cash)}
    if stage == "check":
        out = check25(c, ps, moves, ideas)
        save(OUT25 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("peer_gap", c, ps, moves, {}, ideas)
        save(OUT25 / "peer_gap_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT25 / "frozen.json", {"peer_gap": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["peer_gap"].grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, ideas["peer_gap"], q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT25 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT25 / "frozen.json").read_text())["peer_gap"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("peer_gap", rule, c, ps, moves, ideas, ALPHA25)
        save(OUT25 / "peer_gap_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
