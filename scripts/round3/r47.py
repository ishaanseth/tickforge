"""Round 47: residual momentum in stock futures (docs/round47_plan.md), idea 111.

Round 10's monthly long-short book of stock futures with round 46's score, taken from round 8's share panel: over the
231 trading days that end 21 trading days before the signal day, the intercept of the share's daily return regressed
on Nifty's, divided by the residuals' standard deviation.

Usage: python r47.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r35
from r3common import ROOT, Point, excess_over_market, save, summarise
from r9 import DATA9
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT47 = ROOT / "results" / "round47"
N_TESTS47 = 111  # 110 tests in rounds 1 to 46 and the fund test, 1 idea here
ALPHA47 = 0.05 / N_TESTS47
WINDOW = 231
SKIP = 21
MIN_SHARE = 0.9


def resid_score(panel: Any, i: int, j: int) -> float:
    """Intercept over residual standard deviation of column j's daily return on Nifty's, over the WINDOW trading
    days ending SKIP trading days before day i."""
    hv = np.flatnonzero(panel.have[: i + 1])
    if not len(hv) or hv[-1] != i or len(hv) < WINDOW + SKIP + 1:
        return math.nan
    days = hv[len(hv) - 1 - SKIP - WINDOW + 1 : len(hv) - SKIP]
    x = panel.nifty_rc[days].astype(np.float64)
    y = panel.ret[days, j].astype(np.float64)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < MIN_SHARE * WINDOW:
        return math.nan
    x, y = x[ok], y[ok]
    xc = x - x.mean()
    vx = float(xc @ xc)
    beta = float(xc @ (y - y.mean())) / vx if vx > 0 else 0.0
    alpha = float(y.mean() - beta * x.mean())
    sd = float((y - alpha - beta * x).std(ddof=2))
    return alpha / sd if sd > 0 else math.nan


def make_idea(panel: Any, cols: dict[tuple[int, str], int]) -> Idea10:
    pos = {int(d): k for k, d in enumerate(panel.dates.tolist())}

    def resid(h: Here, sym: str, q: Point) -> float:
        d = int(h.c.days[h.t])
        i, j = pos.get(d), cols.get((d, sym), -1)
        return math.nan if i is None or j < 0 else resid_score(panel, i, j)

    return Idea10(resid, grid(n=(10, 20)))


def check47(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    counts = [sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def setup() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    import r8

    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for p in ps:
        need.setdefault(int(c.days[p.signal]), set()).update(c.fut[p.signal])
    cols = r35.columns(panel, need, DATA9 / "cols47.pkl")
    return c, ps, moves, {"resid_mom": make_idea(panel, cols)}


def main(stage: str) -> None:
    OUT47.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup()
    if stage == "check":
        out = check47(c, ps, moves, ideas["resid_mom"])
        save(OUT47 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT47 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        res = r10.fit10("resid_mom", c, ps, moves, {}, ideas)
        save(OUT47 / "resid_mom_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT47 / "frozen.json", {"resid_mom": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["resid_mom"].grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, ideas["resid_mom"], q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT47 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT47 / "frozen.json").read_text())["resid_mom"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("resid_mom", rule, c, ps, moves, ideas, ALPHA47)
        save(OUT47 / "resid_mom_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
