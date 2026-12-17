"""Round 19: sell the shares nobody is trading, buy the ones everyone is (docs/round19_plan.md).

Round 10's monthly long-short book of stock futures, scored by round 18's volume ratio: each share's
average rupees traded on NSE's cash market over the last 20 days against the 120 days before.

Usage: python r19.py check | fit | diag | test
"""

from __future__ import annotations

import json
import math
import pickle
import sys
from typing import Any

import numpy as np
import r10
from r3common import ROOT, Point, save, summarise
from r9 import DATA9
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT19 = ROOT / "results" / "round19"
N_TESTS19 = 83  # 82 tests in rounds 1 to 18 and the fund test, 1 idea here
ALPHA19 = 0.05 / N_TESTS19
WINDOW = 20
BASE_DAYS = 120
PRICED = 0.8


def value_by_symbol(
    days: np.ndarray, fno: set[str], field: str = "value", cache_name: str = "value19.pkl"
) -> dict[str, np.ndarray]:
    """Rupees traded (or another of round 8's panel fields) in each futures symbol's share on each day, NaN where
    the share had no price that day. Shares are matched by the symbol each carries in that day's share file, as
    round 10 matched returns."""
    import r8

    cache = DATA9 / cache_name
    if cache.exists():
        out: dict[str, np.ndarray] = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script
        return out
    panel = r8.load()
    rows = [r8.read_cm(int(d)) for d in panel.dates.tolist()]
    link: dict[str, str] = {}
    for rs in rows:
        for r in rs or []:
            if r.isin:
                link.setdefault(r.symbol, r.isin)

    def base(r: r8.Row) -> str:
        return r.isin or link.get(r.symbol, "SYM:" + r.symbol)

    parent = r8.chain_isins(rows, base)

    def root(k: str) -> str:
        while k in parent:
            k = parent[k]
        return k

    col = {k: j for j, k in enumerate(panel.isin)}
    at = {int(d): i for i, d in enumerate(panel.dates.tolist())}
    pos = {int(d): i for i, d in enumerate(days.tolist())}
    out = {s: np.full(len(days), np.nan) for s in fno}
    for d, rs in zip(panel.dates.tolist(), rows, strict=True):
        i = pos.get(int(d))
        if i is None:
            continue
        k = at[int(d)]
        for r in rs or []:
            if r.symbol in out and r.series in r8.SERIES:
                j = col.get(root(base(r)), -1)
                if j >= 0 and math.isfinite(float(panel.close[k, j])):
                    out[r.symbol][i] = float(getattr(panel, field)[k, j])
    cache.write_bytes(pickle.dumps(out))
    return out


def make_idea(value: dict[str, np.ndarray]) -> Idea10:
    def volume_ratio(h: Here, sym: str, q: Point) -> float:
        v = value.get(sym)
        lo = h.t + 1 - WINDOW - BASE_DAYS
        if v is None or lo < 0:
            return math.nan
        recent, before = v[h.t + 1 - WINDOW : h.t + 1], v[lo : h.t + 1 - WINDOW]
        a, b = recent[np.isfinite(recent)], before[np.isfinite(before)]
        if len(a) < PRICED * WINDOW or len(b) < PRICED * BASE_DAYS or b.mean() <= 0:
            return math.nan
        return float(a.mean() / b.mean() - 1.0)

    return Idea10(volume_ratio, grid(n=(10, 20)))


def check19(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10]) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    idea = ideas["volume_ratio"]
    counts = [sum(1 for s in r10.scores(c, p, idea, {"n": 20}) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def main(stage: str) -> None:
    OUT19.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    ideas = {"volume_ratio": make_idea(value_by_symbol(c.days, fno))}
    if stage == "check":
        out = check19(c, ps, moves, ideas)
        save(OUT19 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("volume_ratio", c, ps, moves, {}, ideas)
        save(OUT19 / "volume_ratio_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT19 / "frozen.json", {"volume_ratio": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "diag":  # each side of the book on the fit years, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["volume_ratio"].grid:
            r = r10.run10(c, fit_ps, moves, ideas["volume_ratio"], q)
            k = r.net != 0
            rows.append({**q, "long_less_market": summarise(r.months[k], (r.long - r.mkt)[k])["ann_return"],
                         "short_plus_market": summarise(r.months[k], (r.short + r.mkt)[k])["ann_return"],
                         "book_raw": summarise(r.months[k], r.net[k])["ann_return"]})  # fmt: skip
        save(OUT19 / "sides.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT19 / "frozen.json").read_text())["volume_ratio"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("volume_ratio", rule, c, ps, moves, ideas, ALPHA19)
        save(OUT19 / "volume_ratio_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
