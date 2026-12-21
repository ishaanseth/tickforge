"""Round 173: momentum in a book with equal betas on both sides (docs/round173_plan.md), idea 263.

Each monthly period, buy the n stock futures with the highest 12-1 month momentum and sell the n lowest, sizing the
two sides so that each side's weight times its mean 252-day beta is the same.

Usage: python r173.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r134
from betaneutral import BETA_DAYS, slope
from pit import judge
from r3common import ROOT, excess_over_market, qualifies, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, TEST10, Ctx10, Here, Moves, Period10, Run10
from r150 import market_on
from r172 import LOOK, momentum

OUT173 = ROOT / "results" / "round173"
N_TESTS173 = 263  # 262 tests to round 172, 1 idea here
ALPHA173 = 0.05 / N_TESTS173
B_LO, B_HI = 0.2, 3.0
GRID173 = [10, 20]


def side_weights(b_long: float, b_short: float) -> tuple[float, float]:
    """Weights adding to 2 with w_long * b_long == w_short * b_short."""
    s = b_long + b_short
    return 2.0 * b_short / s, 2.0 * b_long / s


class Signals173:
    def __init__(self, c: Ctx10) -> None:
        self.c = c
        self.dates, self.cash = r134.load_cash(c)
        self.mkt, _ = market_on(self.dates)
        self.memo: dict[int, dict[str, tuple[float, float]]] = {}

    def at(self, p: Period10) -> dict[str, tuple[float, float]]:
        """symbol -> (momentum, beta) at the period's signal day."""
        if p.month not in self.memo:
            h = Here(self.c, p.signal, p.expiry)
            end = int(np.searchsorted(self.dates, int(self.c.days[h.t]), side="right"))
            out = {}
            for s in sorted(self.c.fut[h.t]):
                r = self.cash.get(s)
                if r is None or end < max(LOOK, BETA_DAYS):
                    continue
                m = momentum(r[end - LOOK : end])
                b = slope(r[end - BETA_DAYS : end], self.mkt[end - BETA_DAYS : end])
                if math.isfinite(m) and math.isfinite(b):
                    out[s] = (m, min(max(b, B_LO), B_HI))
            self.memo[p.month] = out
        return self.memo[p.month]


def run173(c: Ctx10, ps: list[Period10], moves: Moves, sig: Signals173, n: int) -> Run10:
    cost = r10.side_cost10(c.cost_scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        held = moves.ret.get(p.month, {})
        cand = sorted(((v[0], s) for s, v in sig.at(p).items() if s in held), key=lambda x: (-x[0], x[1]))
        if len(cand) < MIN_MULT * n:
            skipped += 1
            rows.append((p.month, 0.0, 0.0, 0.0, mk[p.month]))
            continue
        longs, shorts = [s for _, s in cand[:n]], [s for _, s in cand[-n:]]
        bl = float(np.mean([sig.at(p)[s][1] for s in longs]))
        bs = float(np.mean([sig.at(p)[s][1] for s in shorts]))
        wl, ws = side_weights(bl, bs)
        lg = wl * (float(np.mean([held[s] for s in longs])) - cost)
        sh = ws * (-float(np.mean([held[s] for s in shorts])) - cost)
        rows.append((p.month, lg + sh, lg, sh, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 5)
    return Run10(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], skipped)


def main(stage: str) -> None:
    OUT173.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    sig = Signals173(c)
    if stage in ("fit", "gross"):
        cs = replace(c, cost_scale=0.0) if stage == "gross" else c
        fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
        rows: list[dict[str, Any]] = []
        for n in GRID173:
            r = run173(cs, fit_ps, moves, sig, n)
            x, b = excess_over_market(r.months, r.net, r.mkt)
            st = summarise(r.months, x)
            skip = r.skipped / len(fit_ps)
            rows.append({"n": n, **st, "beta": b, "skipped": skip,
                         "qualifies": bool(qualifies(st) and skip <= MAX_SKIP_FIT),
                         "monthly": [[int(m), float(v)] for m, v in zip(r.months, x, strict=True)]})  # fmt: skip
            print(stage, n, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"], round(b, 3))
        if stage == "gross":
            save(OUT173 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT173 / "fit.json", {"grid": rows})
        save(OUT173 / "frozen.json", {"momentum_equal_beta": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT173 / "frozen.json").read_text())["momentum_equal_beta"]
        if rule is None:
            raise SystemExit("nothing frozen")
        n, beta = int(rule["n"]), float(rule["beta"])
        test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            r = run173(replace(c, cost_scale=scale), test_ps, moves, sig, n)
            xs[scale] = excess_over_market(r.months, r.net, r.mkt, beta)[0]
        ms = r.months
        out = {"rule": {"n": n}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA173),
               "double_costs": summarise(ms, xs[2.0]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT173 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
