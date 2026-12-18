"""Round 43: buy the stock futures with the least trading against their share's, sell the most (docs/round43_plan.md).

Round 10's monthly long-short book of stock futures, scored by minus the log of the rupees traded in a symbol's
futures over the rupees traded in its share, over the 20 F&O file days up to the signal day.

Usage: python r43.py parse | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from dataclasses import replace
from typing import Any

import numpy as np
import r8
import r10
import r19
from r3common import ROOT, Point, excess_over_market, save, summarise
from r9 import DATA9, file_for
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT43 = ROOT / "results" / "round43"
CACHE43 = DATA9 / "futval43.pkl"
N_TESTS43 = 107  # 106 tests in rounds 1 to 42 and the fund test, 1 idea here
ALPHA43 = 0.05 / N_TESTS43
WINDOW = 20  # F&O file days
MIN_SHARE_DAYS = 15
MIN_SCORED = 0.95
LAKH = 100_000.0

FutValue = list[dict[str, float]]  # per F&O file day: symbol -> rupees traded in its stock futures


def parse43(text: str) -> dict[str, float]:
    """Rupees traded in each symbol's stock futures, all expiries, from either F&O file format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "INSTRUMENT" in keys:
        inst, fut, sym, val, scale = "INSTRUMENT", "FUTSTK", "SYMBOL", "VAL_INLAKH", LAKH
    elif "FinInstrmTp" in keys:
        inst, fut, sym, val, scale = "FinInstrmTp", "STF", "TckrSymb", "TtlTrfVal", 1.0
    else:
        raise ValueError("unknown bhavcopy format")
    out: dict[str, float] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(inst) != fut:
            continue
        try:
            v = float(g.get(val, "") or 0.0) * scale
        except ValueError:
            continue
        if v > 0:
            out[g[sym]] = out.get(g[sym], 0.0) + v
    return out


def futures_value(c: Ctx10) -> FutValue:
    if CACHE43.exists():
        out: FutValue = pickle.loads(CACHE43.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return out
    out = []
    for i, d in enumerate(c.days.tolist()):
        path = file_for(int(d))
        assert path is not None
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            out.append(parse43(z.read(name).decode("utf-8", "replace")))
        if i % 250 == 0:
            print(f"read {d}", file=sys.stderr)
    CACHE43.write_bytes(pickle.dumps(out))
    return out


def make_idea(fv: FutValue, share_value: dict[str, np.ndarray], dates: np.ndarray) -> Idea10:
    """share_value holds each symbol's rupees traded on each of dates (round 8's calendar), NaN with no price."""

    def spec(h: Here, sym: str, q: Point) -> float:
        if h.t + 1 < WINDOW:
            return math.nan
        f = sum(fv[i].get(sym, 0.0) for i in range(h.t + 1 - WINDOW, h.t + 1))
        sv = share_value.get(sym)
        if sv is None or f <= 0:
            return math.nan
        lo = int(np.searchsorted(dates, h.c.days[h.t + 1 - WINDOW], side="left"))
        hi = int(np.searchsorted(dates, h.c.days[h.t], side="right"))
        a = sv[lo:hi].astype(np.float64)
        ok = np.isfinite(a) & (a > 0)
        if ok.sum() < MIN_SHARE_DAYS:
            return math.nan
        return -math.log(f / float(a[ok].sum()))

    return Idea10(spec, grid(n=(10, 20)))


def setup43() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    value = r19.value_by_symbol(dates, fno, "value", "value30_r8days.pkl")  # round 30's cache of the same values
    return c, ps, moves, {"low_speculation": make_idea(futures_value(c), value, dates)}


def check43(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    universe = scored = 0
    counts = []
    for p in fit_ps:
        held = moves.ret.get(p.month, {})
        sc = r10.scores(c, p, idea, {"n": 20})
        universe += len(held)
        n = sum(1 for s in sc if s in held)
        scored += n
        counts.append(n)
    share = scored / max(universe, 1)
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {
        "fit_periods": len(fit_ps),
        "universe": universe,
        "scored": scored,
        "scored_share": share,
        "median_stocks": float(np.median(counts)) if counts else 0.0,
        "min_stocks": int(min(counts)) if counts else 0,
        "share_below_80": short,
        "passes_plan_check": bool(share >= MIN_SCORED),
        "n20_allowed": bool(short <= MAX_SKIP_FIT),
    }


def main(stage: str) -> None:
    OUT43.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup43()
    idea = ideas["low_speculation"]
    if stage == "parse":
        print("futures values cached for", len(futures_value(c)), "days")
    elif stage == "check":
        out = check43(c, ps, moves, idea)
        save(OUT43 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        check = json.loads((OUT43 / "data_check.json").read_text())
        if not check["passes_plan_check"]:
            raise SystemExit("the data check failed")
        if not check["n20_allowed"]:
            idea.grid = [q for q in idea.grid if q["n"] != 20]
        res = r10.fit10("low_speculation", c, ps, moves, {}, ideas)
        save(OUT43 / "low_speculation_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT43 / "frozen.json", {"low_speculation": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in idea.grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, idea, q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT43 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT43 / "frozen.json").read_text())["low_speculation"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("low_speculation", rule, c, ps, moves, ideas, ALPHA43)
        save(OUT43 / "low_speculation_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
