"""Round 11: does round 10's build-up rule work backwards? Short-term reversal in Indian stock futures.

Uses round 10's data, periods, book, costs, fit and test exactly (docs/round11_plan.md). Four ideas:
the build-up rule turned around and frozen as written, a 5-day reversal over every stock, the same
reversal only where open interest fell, and a reversal of the expiry day's own move.

Usage: python r11.py check | fit | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r10
from r3common import ROOT, Point, save
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, TEST10, Ctx10, Here, Idea10, Moves, Period10, contract, grid, price

OUT11 = ROOT / "results" / "round11"
N_TESTS11 = 66  # 62 tests in rounds 1 to 10 and the fund test, 4 ideas here
ALPHA11 = 0.05 / N_TESTS11
FIXED = "buildup_reversed"  # frozen as written, with no fit


def reversal(h: Here, sym: str, q: Point) -> float:
    """Minus the period contract's move over the last q['days'] file days, among stocks whose total
    futures open interest moved as q['oi'] says ('up', 'down' or 'any'). Long the highest score."""
    w = int(q["days"])
    if h.t - w < 0:
        return math.nan
    now, then = h.c.fut[h.t].get(sym), h.c.fut[h.t - w].get(sym)
    if now is None or then is None:
        return math.nan
    oi_now, oi_then = float(now[:, 4].sum()), float(then[:, 4].sum())
    if q["oi"] == "up" and not (oi_then > 0 and oi_now > oi_then):
        return math.nan
    if q["oi"] == "down" and not (oi_then > 0 and oi_now < oi_then):
        return math.nan
    a, b = price(contract(now, h.expiry)), price(contract(then, h.expiry))
    return -(a / b - 1.0) if math.isfinite(a) and math.isfinite(b) and b > 0 else math.nan


KEYS = ("days", "oi")
IDEAS11: dict[str, Idea10] = {
    FIXED: Idea10(reversal, grid(days=(5,), oi=("up",), n=(10,)), KEYS),
    "reversal5": Idea10(reversal, grid(days=(5,), oi=("any",), n=(10, 20)), KEYS),
    "expiry_day": Idea10(reversal, grid(days=(1,), oi=("any",), n=(10, 20)), KEYS),
}
# Idea 65 failed the data check (too few stocks in 13% of fit periods) and is withdrawn by amendment 1;
# it still counts toward the 66 tests. Kept here so the check can be reproduced.
WITHDRAWN = {"unwinding": Idea10(reversal, grid(days=(5,), oi=("down",), n=(10, 20)), KEYS)}
LABELS11 = {
    FIXED: "63. The build-up rule reversed (fixed)",
    "reversal5": "64. Five-day reversal",
    "unwinding": "65. Reversal where open interest fell (mine)",
    "expiry_day": "66. Expiry-day reversal (random)",
}


def check11(c: Ctx10, ps: list[Period10], moves: Moves) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    out: dict[str, Any] = {}
    ok = True
    for name, idea in {**IDEAS11, **WITHDRAWN}.items():
        q = idea.grid[0]
        counts = [sum(1 for s in r10.scores(c, p, idea, q) if s in moves.ret.get(p.month, {})) for p in fit_ps]
        short = sum(1 for n in counts if n < MIN_MULT * 10) / max(len(counts), 1)
        out[name] = {"median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)), "share_below_40": short}
        ok &= short <= MAX_SKIP_FIT or name in WITHDRAWN
    return {"fit_periods": len(fit_ps), "coverage_at_n10": out, "passes_plan_check": bool(ok)}


def freeze(name: str, res: dict[str, Any]) -> dict[str, Any] | None:
    """The fixed idea is frozen as written; the others take their best qualifying point, if any."""
    row = res["grid"][0] if name == FIXED else res["frozen"]
    if row is None:
        return None
    keys = list(IDEAS11[name].grid[0])
    return {"params": keys, **{k: row[k] for k in keys}, "beta": row["beta"], "sharpe": row["sharpe"],
            "t_nw": row["t_nw"], "ann_return": row["ann_return"]}  # fmt: skip


def main(stage: str) -> None:
    OUT11.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    if stage == "check":
        out = check11(c, ps, moves)
        save(OUT11 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        cache: dict[Any, Any] = {}
        frozen = {}
        for name in IDEAS11:
            res = r10.fit10(name, c, ps, moves, cache, IDEAS11)
            save(OUT11 / f"{name}_fit.json", res)
            frozen[name] = freeze(name, res)
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen[name])
        save(OUT11 / "frozen.json", frozen)
    elif stage == "test":
        frozen = json.loads((OUT11 / "frozen.json").read_text())
        for name, rule in frozen.items():
            if rule is None:
                continue
            res = r10.test10(name, rule, c, ps, moves, IDEAS11, ALPHA11)
            res["test"] = list(TEST10)
            save(OUT11 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
