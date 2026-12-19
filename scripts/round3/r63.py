"""Round 63: changes in call and put implied volatility (docs/round63_plan.md), idea 127.

The first round under docs/METHOD.md. On each monthly expiry day, score stocks by the month's change in at-the-money
call and put implied volatility (An, Ang, Bali and Cakici 2014), and from the next day's close hold round 10's
long-short book of stock futures to the next expiry.

Usage: python r63.py check | fit | gross | test
"""

from __future__ import annotations

import bisect
import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import pit
import r10
from r3common import ROOT, excess_over_market, save, summarise
from r10 import FIT10, TEST10, Ctx10, Here, Idea10, Period10, grid

OUT63 = ROOT / "results" / "round63"
N_TESTS63 = 127  # 126 tests in rounds 1 to 62 and the fund test, 1 idea here
ALPHA63 = 0.05 / N_TESTS63
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


def atm_call_put(h: Here, sym: str) -> tuple[float, float] | None:
    """Call and put implied volatility at the strike nearest the future that has both."""
    got = r10._ivs(h, sym)
    if got is None:
        return None
    f, iv = got
    both = sorted({k for (k, call) in iv if call and (k, False) in iv}, key=lambda k: (abs(k - f), k))
    return (iv[(both[0], True)], iv[(both[0], False)]) if both else None


def changes(h: Here, sym: str) -> tuple[float, float] | None:
    """(change in call IV, change in put IV) from the previous expiry day to this one, or None."""
    c = h.c
    j = bisect.bisect_left(c.expiries, h.t)
    if j == 0 or j > len(c.expiries) or c.expiries[j - 1] >= h.t:
        return None
    prev = c.expiries[j - 1]
    now = atm_call_put(h, sym)
    then = atm_call_put(Here(c, prev, int(c.days[h.t])), sym)
    if now is None or then is None:
        return None
    return now[0] - then[0], now[1] - then[1]


def iv_change(h: Here, sym: str, q: dict[str, Any]) -> float:
    d = changes(h, sym)
    if d is None:
        return math.nan
    dc, dp = d
    return {"both": dc - dp, "call": dc, "put": -dp}[str(q["score"])]


IDEAS63 = {"iv_change": Idea10(iv_change, grid(score=("both", "call", "put"), n=(10, 20)), ("score",))}


def check(c: Ctx10, ps: list[Period10]) -> dict[str, Any]:
    fit = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    counts = [len(r10.scores(c, p, IDEAS63["iv_change"], {"score": "both", "n": 10})) for p in fit]
    return {"fit_periods": len(fit), "stocks_median": float(np.median(counts)), "stocks_min": int(min(counts)),
            "periods_below_80": sum(1 for n in counts if n < 80)}  # fmt: skip


def series(c: Ctx10, ps: list[Period10], moves: r10.Moves, q: dict[str, Any], scale: float, beta: float | None,
           cache: dict[Any, Any]) -> tuple[r10.Run10, np.ndarray, float]:  # fmt: skip
    r = r10.run10(replace(c, cost_scale=scale), ps, moves, IDEAS63["iv_change"], q, cache)
    x, b = excess_over_market(r.months, r.net, r.mkt, beta)
    return r, x, b


def main(stage: str) -> None:
    OUT63.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    if stage == "check":
        res = check(c, ps)
        save(OUT63 / "data_check.json", res)
        print(res)
        return
    moves = r10.stock_moves(c, ps)
    cache: dict[Any, Any] = {}
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for q in IDEAS63["iv_change"].grid:
            r, x, b = series(c, fit_ps, moves, q, scale, None, cache)
            st = summarise(r.months, x)
            share = r.skipped / max(len(fit_ps), 1)
            ok = bool(st["t_nw"] >= 2 and st["years_up"] * 2 > st["years"] and share <= r10.MAX_SKIP_FIT)
            rows.append({**q, **{k: st[k] for k in (*KEEP, "t_nw", "mean_month")}, "beta": b, "skipped": r.skipped,
                         "qualifies": ok})  # fmt: skip
            print(q, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"], r.skipped)
        if stage == "gross":
            save(OUT63 / "gross.json", rows)
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        save(OUT63 / "fit.json", {"grid": rows})
        save(OUT63 / "frozen.json", {"iv_change": best})
        print("frozen", best)
    elif stage == "test":
        rule = json.loads((OUT63 / "frozen.json").read_text())["iv_change"]
        if rule is None:
            raise SystemExit("nothing frozen")
        q = {"score": rule["score"], "n": rule["n"]}
        test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
        beta = float(rule["beta"])
        r, x, _ = series(c, test_ps, moves, q, 1.0, beta, cache)
        _, x15, _ = series(c, test_ps, moves, q, 1.5, beta, cache)
        _, x2, _ = series(c, test_ps, moves, q, 2.0, beta, cache)
        res = {"rule": q, "beta": beta, **pit.judge(r.months, x, x15, ALPHA63)}
        halves = {tag: summarise(r.months[(r.months >= lo) & (r.months <= hi)], x[(r.months >= lo) & (r.months <= hi)])
                  for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, TEST10[1]))}  # fmt: skip
        res["checks"] = {**res["checks"]}
        res["reported"] = {
            "double_costs": {k: summarise(r.months, x2)[k] for k in KEEP},
            **{k: {q2: v[q2] for q2 in KEEP} for k, v in halves.items()},
            "long_side_vs_market": {k: summarise(r.months, r.long - r.mkt)[k] for k in KEEP},
            "short_side_vs_market": {k: summarise(r.months, r.short + r.mkt)[k] for k in KEEP},
            "skipped": r.skipped,
        }
        res["monthly"] = [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)]
        save(OUT63 / "test.json", res)
        print(json.dumps({k: v for k, v in res.items() if k != "monthly"}, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
