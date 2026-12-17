"""Round 28: score stock futures by their shares' overnight moves (docs/round28_plan.md).

Round 10's monthly long-short book of stock futures. Each share's overnight move on a day is the log of its open over
the previous close in that day's NSE share file; the score is the sum over the last WINDOW share-file days.

Usage: python r28.py check | fit | gross | test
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
from r3common import ROOT, Point, excess_over_market, save, summarise
from r9 import DATA9
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, Ctx10, Here, Idea10, Moves, Period10, grid

OUT28 = ROOT / "results" / "round28"
N_TESTS28 = 92  # 91 tests in rounds 1 to 27 and the fund test, 1 idea here
ALPHA28 = 0.05 / N_TESTS28
WINDOW = 20
MIN_DAYS = 15
FIRST_DAY = 20160101  # round 10's days start in 2016; the score needs only 20 days


def parse_overnight(text: str) -> dict[str, float]:
    """Log of open over previous close by symbol, from either share-file format; the EQ row where there are two."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        sym, ser, op, pv = "SYMBOL", "SERIES", "OPEN", "PREVCLOSE"
    elif "SctySrs" in keys:
        sym, ser, op, pv = "TckrSymb", "SctySrs", "OpnPric", "PrvsClsgPric"
    else:
        raise ValueError("unknown bhavcopy format")
    out: dict[str, tuple[str, float]] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g[ser] not in r8.SERIES:
            continue
        try:
            o, p = float(g[op]), float(g[pv])
        except ValueError:
            continue
        if o <= 0 or p <= 0:
            continue
        if g[sym] not in out or g[ser] == "EQ":
            out[g[sym]] = (g[ser], math.log(o / p))
    return {s: v for s, (_, v) in out.items()}


def overnight_by_symbol(dates: np.ndarray, fno: set[str]) -> dict[str, np.ndarray]:
    """Each futures symbol's overnight move on each of dates, NaN where its share had none."""
    cache = DATA9 / "overnight28.pkl"
    if cache.exists():
        got: dict[str, np.ndarray] = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script
        return got
    out = {s: np.full(len(dates), np.nan) for s in fno}
    for i, d in enumerate(dates.tolist()):
        path = r8.DATA8 / "cm" / f"{int(d)}.zip"
        if int(d) < FIRST_DAY or not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            on = parse_overnight(z.read(name).decode("utf-8", "replace"))
        for s, v in on.items():
            if s in out:
                out[s][i] = v
    cache.write_bytes(pickle.dumps(out))
    return out


def make_idea(on: dict[str, np.ndarray], dates: np.ndarray) -> Idea10:
    """on holds each symbol's overnight move on each of dates (round 8's calendar)."""

    def overnight(h: Here, sym: str, q: Point) -> float:
        x = on.get(sym)
        t = int(np.searchsorted(dates, h.c.days[h.t], side="right")) - 1  # the signal day, or the last before it
        if x is None or t + 1 < WINDOW:
            return math.nan
        w = x[t + 1 - WINDOW : t + 1]
        w = w[np.isfinite(w)]
        if len(w) < MIN_DAYS:
            return math.nan
        v = float(w.sum())
        return v if q["side"] == "high" else -v

    return Idea10(overnight, grid(side=("high", "low"), n=(10, 20)), ("side",))


def setup28() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    return c, ps, moves, {"overnight": make_idea(overnight_by_symbol(dates, fno), dates)}


def check28(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10]) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    idea = ideas["overnight"]
    q = {"side": "high", "n": 20}
    counts = [sum(1 for s in r10.scores(c, p, idea, q) if s in moves.ret.get(p.month, {})) for p in fit_ps]
    short = sum(1 for n in counts if n < MIN_MULT * 20) / max(len(counts), 1)
    return {"fit_periods": len(fit_ps), "median_stocks": float(np.median(counts)), "min_stocks": int(min(counts)),
            "share_below_80": short, "passes_plan_check": bool(short <= MAX_SKIP_FIT)}  # fmt: skip


def main(stage: str) -> None:
    OUT28.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup28()
    if stage == "check":
        out = check28(c, ps, moves, ideas)
        save(OUT28 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        res = r10.fit10("overnight", c, ps, moves, {}, ideas)
        save(OUT28 / "overnight_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["side", "n"], "side": fz["side"], "n": fz["n"],
                                           "beta": fz["beta"], "sharpe": fz["sharpe"], "t_nw": fz["t_nw"],
                                           "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT28 / "frozen.json", {"overnight": frozen})
        for r in res["grid"]:
            print(r["side"], r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years with no costs, a description only
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows = []
        for q in ideas["overnight"].grid:
            r = r10.run10(replace(c, cost_scale=0.0), fit_ps, moves, ideas["overnight"], q)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"], "beta": b})
        save(OUT28 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT28 / "frozen.json").read_text())["overnight"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("overnight", rule, c, ps, moves, ideas, ALPHA28)
        save(OUT28 / "overnight_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
