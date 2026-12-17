"""Round 15: three stock-futures signals from the shares' own past (docs/round15_plan.md).

Round 10's data, periods, book, costs, fit and test, with three new scores built only from each share's
daily return and the Nifty future's daily excess return up to the signal day: betting against beta,
lottery stocks and steady winners.

Usage: python r15.py check | fit | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r10
from r3common import ROOT, Point, save
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT15 = ROOT / "results" / "round15"
N_TESTS15 = 77  # 74 tests in rounds 1 to 14 and the fund test, 3 ideas here
ALPHA15 = 0.05 / N_TESTS15
MIN_SHARE = 0.8
MAX_DAYS = 21
MAX_NEED = 17
STEADY_DAYS = 120


def past(c: Ctx10, sym: str, t: int, w: int) -> np.ndarray | None:
    """The share's daily returns over the w days ending at t, or None without them all in the panel."""
    r = c.cash.get(sym)
    if r is None or t - w + 1 < 0:
        return None
    out: np.ndarray = r[t - w + 1 : t + 1]
    return out


def beta(h: Here, sym: str, q: Point) -> float:
    """Minus the share's beta to the Nifty future over the last q['window'] days."""
    w = int(q["window"])
    r = past(h.c, sym, h.t, w)
    if r is None:
        return math.nan
    m = h.c.mkt[h.t - w + 1 : h.t + 1]
    ok = np.isfinite(r) & np.isfinite(m)
    if ok.sum() < MIN_SHARE * w:
        return math.nan
    mv = m[ok] - m[ok].mean()
    var = float(mv @ mv)
    return -float(mv @ (r[ok] - r[ok].mean())) / var if var > 0 else math.nan


def lottery(h: Here, sym: str, q: Point) -> float:
    """Minus the largest daily share return in the last 21 days."""
    r = past(h.c, sym, h.t, MAX_DAYS)
    if r is None:
        return math.nan
    r = r[np.isfinite(r)]
    return -float(r.max()) if len(r) >= MAX_NEED else math.nan


def steady(h: Here, sym: str, q: Point) -> float:
    """Share of up days less share of down days over the last 120 days."""
    r = past(h.c, sym, h.t, STEADY_DAYS)
    if r is None:
        return math.nan
    r = r[np.isfinite(r)]
    if len(r) < MIN_SHARE * STEADY_DAYS:
        return math.nan
    return float((r > 0).mean() - (r < 0).mean())


IDEAS15: dict[str, Idea10] = {
    "against_beta": Idea10(beta, grid(window=(60, 120), n=(10, 20)), ("window",)),
    "lottery": Idea10(lottery, grid(n=(10, 20))),
    "steady": Idea10(steady, grid(n=(10, 20))),
}
LABELS15 = {
    "against_beta": "75. Betting against beta",
    "lottery": "76. Lottery stocks",
    "steady": "77. Steady winners (mine)",
}


def check15(c: Ctx10, ps: list[Period10], moves: Moves) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    out: dict[str, Any] = {}
    ok = True
    for name, idea in IDEAS15.items():
        q = max(idea.grid, key=lambda x: int(x.get("window", 0)))
        counts = [sum(1 for s in r10.scores(c, p, idea, q) if s in moves.ret.get(p.month, {})) for p in fit_ps]
        short = sum(1 for n in counts if n < MIN_MULT * 10) / max(len(counts), 1)
        out[name] = {"median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)), "share_below_40": short}
        ok &= short <= MAX_SKIP_FIT
    return {"fit_periods": len(fit_ps), "coverage_at_n10": out, "passes_plan_check": bool(ok)}


def freeze(name: str, res: dict[str, Any]) -> dict[str, Any] | None:
    fz = res["frozen"]
    if fz is None:
        return None
    keys = list(IDEAS15[name].grid[0])
    return {"params": keys, **{k: fz[k] for k in keys}, "beta": fz["beta"], "sharpe": fz["sharpe"],
            "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip


def main(stage: str) -> None:
    OUT15.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    if stage == "check":
        out = check15(c, ps, moves)
        save(OUT15 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        cache: dict[Any, Any] = {}
        frozen = {}
        for name in IDEAS15:
            res = r10.fit10(name, c, ps, moves, cache, IDEAS15)
            save(OUT15 / f"{name}_fit.json", res)
            frozen[name] = freeze(name, res)
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen[name])
        save(OUT15 / "frozen.json", frozen)
    elif stage == "test":
        frozen = json.loads((OUT15 / "frozen.json").read_text())
        for name, rule in frozen.items():
            if rule is None:
                continue
            res = r10.test10(name, rule, c, ps, moves, IDEAS15, ALPHA15)
            save(OUT15 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
