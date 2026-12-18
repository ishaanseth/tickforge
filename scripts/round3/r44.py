"""Round 44: buy the stock futures cheapest against their share and sell the dearest, with the gap measured at the
close where the book trades (docs/round44_plan.md).

Round 41's score, reversed as in round 42, taken on the entry day (the day after the expiry) instead of the expiry
day, on round 10's machine. The frozen rule must also make money in the test years on the futures' own prices.

Usage: python r44.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r8
import r10
import r41
import r42
from r3common import ROOT, Point, excess_over_market, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, TEST10, Ctx10, Here, Idea10, Moves, Period10, grid

OUT44 = ROOT / "results" / "round44"
N_TESTS44 = 108  # 107 tests in rounds 1 to 43 and the fund test, 1 idea here
ALPHA44 = 0.05 / N_TESTS44


def entry_closes(c: Ctx10, ps: list[Period10]) -> r41.Closes:
    """Each entry day's share closes from round 8's share file, by symbol, in the EQ, BE or BZ series."""
    out: r41.Closes = {}
    for p in ps:
        day: dict[str, float] = {}
        for r in r8.read_cm(int(c.days[p.entry])) or []:
            if r.series in r8.SERIES and r.close > 0:
                day.setdefault(r.symbol, r.close)
        out[p.entry] = day
    return out


def make_idea(closes: r41.Closes) -> Idea10:
    def cheap_at_entry(h: Here, sym: str, q: Point) -> float:
        b = r41.raw_basis(h.c, closes, h.t + 1, h.expiry, sym)  # round 10's entry is the day after the signal
        return -b if math.isfinite(b) and abs(b) <= r41.MAX_BASIS else math.nan

    return Idea10(cheap_at_entry, grid(n=(10, 20)))


def setup44() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10], r41.Closes]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    closes = entry_closes(c, ps)
    return c, ps, moves, {"cheap_at_entry": make_idea(closes)}, closes


def check44(c: Ctx10, ps: list[Period10], moves: Moves, closes: r41.Closes, idea: Idea10) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    universe = found = dropped = 0
    counts = []
    for p in fit_ps:
        held = moves.ret.get(p.month, {})
        for sym in held:
            universe += 1
            b = r41.raw_basis(c, closes, p.entry, p.expiry, sym)
            if math.isfinite(b):
                found += 1
                dropped += abs(b) > r41.MAX_BASIS
        counts.append(sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in held))
    found_share = found / max(universe, 1)
    dropped_share = dropped / max(found, 1)
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {
        "fit_periods": len(fit_ps),
        "universe": universe,
        "found": found,
        "found_share": found_share,
        "dropped": dropped,
        "dropped_share": dropped_share,
        "median_stocks": float(np.median(counts)) if counts else 0.0,
        "min_stocks": int(min(counts)) if counts else 0,
        "share_below_80": short,
        "passes_plan_check": bool(found_share >= r41.MIN_FOUND and dropped_share <= r41.MAX_DROPPED),
        "n20_allowed": bool(short <= MAX_SKIP_FIT),
    }


def passes44(main: dict[str, Any], fut_only: dict[str, Any]) -> bool:
    return bool(r10.passes10(main, ALPHA44) and fut_only["mean_month"] > 0)


def split(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10, n: int) -> dict[str, Any]:
    """Cheap minus dear, per month: the futures' return, the shares' own return and the gap at entry."""
    rows = []
    for p in ps:
        held = moves.ret.get(p.month, {})
        sc = r10.scores(c, p, idea, {"n": n})
        pick = r10.long_short10(sc, held, n)
        if pick is None:
            continue
        cheap, dear = pick

        def share(sym: str, p: Period10 = p) -> float:
            r = c.cash.get(sym)
            a = r[p.entry + 1 : p.exit + 1] if r is not None else np.array([math.nan])
            return float(np.prod(1 + a) - 1) if np.isfinite(a).all() else math.nan

        rows.append((
            float(np.mean([held[s] for s in cheap]) - np.mean([held[s] for s in dear])),
            float(np.nanmean([share(s) for s in cheap]) - np.nanmean([share(s) for s in dear])),
            float(np.mean([sc[s] for s in cheap]) - np.mean([sc[s] for s in dear])),
        ))  # fmt: skip
    a = np.array(rows).reshape(-1, 3)
    return {"n": n, "periods": len(rows), "futures_cheap_minus_dear_month": float(a[:, 0].mean()),
            "shares_cheap_minus_dear_month": float(np.nanmean(a[:, 1])),
            "gap_at_entry": float(a[:, 2].mean())}  # fmt: skip


def main(stage: str) -> None:
    OUT44.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas, closes = setup44()
    idea = ideas["cheap_at_entry"]
    if stage == "check":
        out = check44(c, ps, moves, closes, idea)
        save(OUT44 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        check = json.loads((OUT44 / "data_check.json").read_text())
        if not check["passes_plan_check"]:
            raise SystemExit("the data check failed")
        if not check["n20_allowed"]:
            idea.grid = [q for q in idea.grid if q["n"] != 20]
        res = r10.fit10("cheap_at_entry", c, ps, moves, {}, ideas)
        save(OUT44 / "cheap_at_entry_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT44 / "frozen.json", {"cheap_at_entry": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, and the split of the gain; a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in idea.grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, idea, q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b,
                         "split": split(c, fit_ps, moves, idea, int(q["n"]))})  # fmt: skip
        save(OUT44 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT44 / "frozen.json").read_text())["cheap_at_entry"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("cheap_at_entry", rule, c, ps, moves, ideas, ALPHA44)
        test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
        fo, kept = r42.futures_only(c, test_ps, moves)
        r = r10.run10(c, test_ps, fo, idea, {"n": rule["n"]})
        x, _ = excess_over_market(r.months, r.net, r.mkt, float(rule["beta"]))
        st = summarise(r.months, x)
        res["checks"]["futures_only"] = {**{k: st[k] for k in ("mean_month", "ann_return", "sharpe", "p_one_sided",
                                                                 "years_up", "years")},
                                         "round10_returns_used": kept}  # fmt: skip
        res["checks"]["split"] = split(c, test_ps, moves, idea, int(rule["n"]))
        res["passes_round10"] = res["passes"]
        res["passes"] = passes44(res, st)
        res["monthly_futures_only"] = [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)]
        save(OUT44 / "cheap_at_entry_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
