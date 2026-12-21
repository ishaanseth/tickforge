"""Round 166: selling stock futures after a jump on heavy trading (docs/round166_plan.md), idea 256.

Round 20's book: at each monthly expiry, sell the n stock futures with the highest round 161 score (the 3-day return
less the Nifty's around the share's heaviest abnormal trading day in the last 63 share-file days) and buy Nifty
futures for the same total.

Usage: python r166.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r132
import r134
from pit import judge
from r3common import ROOT, excess_over_market, qualifies, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, TEST10, Ctx10, Here, Idea10, Moves, Period10, Run10, grid
from r20 import nifty_cost
from r150 import market_on
from r161 import BASE, WINDOW, event_score

OUT166 = ROOT / "results" / "round166"
N_TESTS166 = 256  # 255 tests to round 165, 1 idea here
ALPHA166 = 0.05 / N_TESTS166
GRID166 = [10, 20]


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    tdays, trades = r132.load_trades({s for day in c.fut for s in day})
    pos = np.searchsorted(tdays, dates)
    found = (pos < len(tdays)) & (tdays[np.minimum(pos, len(tdays) - 1)] == dates)
    mkt, _ = market_on(dates)
    span = WINDOW + BASE + 1

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r, tv = cash.get(sym), trades.get(sym)
        if r is None or tv is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        if end < span:
            return math.nan
        v = np.full(span, np.nan)
        f = found[end - span : end]
        v[f] = tv[pos[end - span : end][f], 0]
        return event_score(r[end - span : end], v, mkt[end - span : end])

    return Idea10(score, grid(n=(20,)))


def run166(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10, n: int, cache: dict[int, Any]) -> Run10:
    """Long the Nifty leg less its costs, short the n highest scores less theirs."""
    cost, ncost = r10.side_cost10(c.cost_scale), nifty_cost(c.cost_scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        if p.month not in cache:
            cache[p.month] = r10.scores(c, p, idea, {"n": n})
        sc, held = cache[p.month], moves.ret.get(p.month, {})
        cand = sorted(((-v, s) for s, v in sc.items() if s in held and math.isfinite(v)))
        if len(cand) < MIN_MULT * n:
            skipped += 1
            rows.append((p.month, 0.0, 0.0, 0.0, mk[p.month]))
            continue
        names = [s for _, s in cand[:n]]
        lg = mk[p.month] - ncost
        sh = -float(np.mean([held[s] for s in names])) - cost
        rows.append((p.month, lg + sh, lg, sh, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 5)
    return Run10(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], skipped)


def main(stage: str) -> None:
    OUT166.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    idea = make_idea(c)
    cache: dict[int, Any] = {}
    if stage in ("fit", "gross"):
        cs = replace(c, cost_scale=0.0) if stage == "gross" else c
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows: list[dict[str, Any]] = []
        for n in GRID166:
            r = run166(cs, fit_ps, moves, idea, n, cache)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            skip = r.skipped / len(fit_ps)
            rows.append({"n": n, **st, "beta": b, "skipped": skip,
                         "qualifies": bool(qualifies(st) and skip <= MAX_SKIP_FIT),
                         "monthly": [[int(m), float(v)] for m, v in zip(r.months, x, strict=True)]})  # fmt: skip
            print(stage, n, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"], round(b, 3))
        if stage == "gross":
            save(OUT166 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT166 / "fit.json", {"grid": rows})
        save(OUT166 / "frozen.json", {"jump_short": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT166 / "frozen.json").read_text())["jump_short"]
        if rule is None:
            raise SystemExit("nothing frozen")
        n, beta = int(rule["n"]), float(rule["beta"])
        test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            r = run166(replace(c, cost_scale=scale), test_ps, moves, idea, n, cache)
            xs[scale] = excess_over_market(r.months, r.net, r.mkt, beta)[0]
        ms = r.months
        out = {"rule": {"n": n}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA166),
               "double_costs": summarise(ms, xs[2.0]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT166 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
