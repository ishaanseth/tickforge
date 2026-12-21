"""Round 184: buying the tax year's biggest losers (docs/round184_plan.md), idea 274.

Round 8's 200 most traded shares; at the close of March's last trading day, score each by its return over the tax
year, buy the N biggest losers at the next close against a Nifty futures short, and sell at April's last close.

Usage: python r184.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from itertools import pairwise
from typing import Any

import numpy as np
import r8
from pit import judge
from r3common import ROOT, Point, qualifies, save, summarise
from r5common import side_costs
from r8 import Panel, Signals, beyond8, grid, stock_costs

OUT184 = ROOT / "results" / "round184"
N_TESTS184 = 274  # 273 tests to round 183, 1 idea here
ALPHA184 = 0.05 / N_TESTS184
FIT184 = (20100101, 20201231)
TEST184 = (20210101, 20261130)
GRID184: list[Point] = grid(n=(20, 40))
MIN_DAYS = 200


def march_ends(p: Panel, s: Signals) -> list[int]:
    """Month-end indices that close a March."""
    return [int(t) for t in s.me if (int(p.dates[t]) // 100) % 100 == 3]


def scores(p: Panel, s: Signals, t: int, t_prev: int) -> np.ndarray:
    """Tax-year return from t_prev to t for the eligible shares with enough closes (NaN elsewhere)."""
    out = np.full(len(p.isin), np.nan)
    el = s.elig.get(t, np.zeros(0, np.int64))
    if len(el) == 0:
        return out
    days = s.nprice[t + 1, el] - s.nprice[t_prev + 1, el]
    r = s.index[t, el] / s.index[t_prev, el] - 1.0
    ok = (days >= MIN_DAYS) & np.isfinite(r) & np.isfinite(p.close[t, el])
    out[el[ok]] = r[ok]
    return out


def event_book(p: Panel, picks: dict[int, np.ndarray]) -> np.ndarray:
    """Daily net return: each pick (a March month end) bought at the next close, hedged with a Nifty futures short of
    the same value, held with drifting weights to April's last close; zero on days with no position."""
    n = len(p.dates)
    have = np.flatnonzero(p.have)
    out = np.full(n, np.nan)
    buy, sell = stock_costs(p.cost_scale)
    fbuy, fsell = side_costs("nifty", p.cost_scale)
    expiry = set(p.expiry.tolist())
    first = min(picks) if picks else n
    out[have[have > first]] = 0.0
    for t, sel in picks.items():
        k = int(np.searchsorted(have, t))
        if k + 1 >= len(have) or len(sel) == 0:
            continue
        entry = int(have[k + 1])
        ym = int(p.dates[entry]) // 100
        exits = [int(d) for d in have[k + 1 :] if int(p.dates[d]) // 100 == ym or (ym % 100 == 3 and
                 int(p.dates[d]) // 100 == ym + 1)]  # fmt: skip
        exits = [d for d in exits if (int(p.dates[d]) // 100) % 100 == 4]
        if not exits:
            continue
        stop = exits[-1]
        w = {int(j): 1.0 / len(sel) for j in sel}
        hedge = 1.0
        out[entry] = out[entry] - (buy + fsell)
        for i in have[(have > entry) & (have <= stop)]:
            gross, growth = 0.0, {}
            for j, v in w.items():
                r = float(p.ret[i, j])
                r = r if np.isfinite(r) else 0.0
                gross += v * r
                growth[j] = v * (1.0 + r)
            gross -= hedge * float(p.nifty_rc[i])
            cost = (fbuy + fsell) * hedge if i in expiry and i < stop else 0.0
            if i == stop:
                cost += sell * sum(growth.values()) + fbuy * hedge * (1.0 + float(p.nifty_rc[i]))
            out[i] = gross - cost
            nav = 1.0 + gross
            w = {j: g / nav for j, g in growth.items()}
            hedge = hedge * (1.0 + float(p.nifty_rc[i])) / nav
    return out


def all_scores(p: Panel, s: Signals) -> dict[int, np.ndarray]:
    ends = march_ends(p, s)
    return {t: scores(p, s, t, prev) for prev, t in pairwise(ends)}


def picks184(sc: dict[int, np.ndarray], n: int) -> dict[int, np.ndarray]:
    out = {}
    for t, x in sc.items():
        ok = np.flatnonzero(np.isfinite(x))
        if len(ok) >= 2 * n:
            out[t] = ok[np.argsort(x[ok], kind="stable")[:n]]
    return out


def main(stage: str) -> None:
    OUT184.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    sc = all_scores(p, s)
    if stage == "check":
        fit = {int(p.dates[t]) // 100: int(np.isfinite(x).sum()) for t, x in sc.items()
               if FIT184[0] <= int(p.dates[t]) <= FIT184[1]}  # fmt: skip
        res = {"fit_marches": fit, "min_scored": min(fit.values()),
               "passes_plan_check": bool(len(fit) == 11 and min(fit.values()) >= 80)}  # fmt: skip
        save(OUT184 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT184 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        panel = replace(p, cost_scale=0.0) if stage == "gross" else p
        rows: list[dict[str, Any]] = []
        for q in GRID184:
            ret = event_book(panel, picks184(sc, int(q["n"])))
            ms, x, b = beyond8(panel, ret, *FIT184)
            st = summarise(ms, x)
            rows.append({**q, **st, "beta": b, "qualifies": qualifies(st),
                         "monthly": [[int(a), float(v)] for a, v in zip(ms, x, strict=True)]})  # fmt: skip
            aprils = [round(float(v), 4) for a, v in zip(ms, x, strict=True) if a % 100 == 4]
            print(stage, q, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                  round(b, 3), aprils)  # fmt: skip
        if stage == "gross":
            save(OUT184 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT184 / "fit.json", {"grid": rows})
        save(OUT184 / "frozen.json", {"tax_losers": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT184 / "frozen.json").read_text())["tax_losers"]
        if rule is None:
            raise SystemExit("nothing frozen")
        chosen = picks184(sc, int(rule["n"]))
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            ret = event_book(replace(p, cost_scale=scale), chosen)
            ms, xs[scale], _ = beyond8(p, ret, *TEST184, beta)
        out: dict[str, Any] = {"rule": {"n": rule["n"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA184),
                               "double_costs": summarise(ms, xs[2.0]),
                               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT184 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
