"""Round 20: sell the most neglected stock futures, buy Nifty (docs/round20_plan.md).

Round 10's periods, stock futures, returns and costs, and round 19's volume ratio. At each expiry, sell the
20 stock futures whose shares' rupee trading has fallen furthest, and buy Nifty futures for the same total.
One fixed rule, no grid.

Usage: python r20.py fit | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r19
from r3common import ROOT, excess_over_market, qualifies, save, summarise
from r5common import side_costs
from r10 import FIT10, MAX_SKIP_FIT, MIN_MULT, TEST10, Ctx10, Idea10, Moves, Period10, Run10, passes10, window

OUT20 = ROOT / "results" / "round20"
N_TESTS20 = 84  # 83 tests in rounds 1 to 19 and the fund test, 1 rule here
ALPHA20 = 0.05 / N_TESTS20
N20 = 20
LABEL20 = "84. Neglected stock futures short, Nifty long"


def nifty_cost(scale: float = 1.0) -> float:
    """Cost of a buy plus a sale, per rupee of Nifty futures."""
    buy, sell = side_costs("nifty", scale)
    return buy + sell


def most_neglected(sc: dict[str, float], held: dict[str, float], n: int) -> list[str] | None:
    """The n lowest scores among stocks that could be held; None if fewer than MIN_MULT * n."""
    cand = sorted((v, s) for s, v in sc.items() if s in held)
    if len(cand) < MIN_MULT * n:
        return None
    return [s for _, s in cand[:n]]


def run20(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10, cache: dict[Any, Any] | None = None) -> Run10:
    """The book by period: long is the Nifty leg less its costs, short the fall of the sold stocks less theirs."""
    cost, ncost = r10.side_cost10(c.cost_scale), nifty_cost(c.cost_scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        sc = cache.get(p.month) if cache is not None else None
        if sc is None:
            sc = r10.scores(c, p, idea, {"n": N20})
            if cache is not None:
                cache[p.month] = sc
        held = moves.ret.get(p.month, {})
        names = most_neglected(sc, held, N20)
        if names is None:
            skipped += 1
            rows.append((p.month, 0.0, 0.0, 0.0, mk[p.month]))
            continue
        lg = mk[p.month] - ncost
        sh = -float(np.mean([held[s] for s in names])) - cost
        rows.append((p.month, lg + sh, lg, sh, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 5)
    return Run10(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], skipped)


def fit20(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10) -> dict[str, Any]:
    """The fit years, as a description only (the rule was chosen after seeing rounds 18 and 19), and the frozen beta."""
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    r = run20(c, fit_ps, moves, idea)
    x, b = excess_over_market(r.months, r.net, r.mkt)
    st = summarise(r.months, x)
    share = r.skipped / max(len(fit_ps), 1)
    keep = ("ann_return", "sharpe", "t_nw", "years_up", "years")
    return {"n": N20, "fit": list(FIT10), **st, "beta": b, "skipped": r.skipped, "skipped_share": share,
            "would_qualify": bool(qualifies(st) and share <= MAX_SKIP_FIT),
            "raw": {k: summarise(r.months, r.net)[k] for k in keep}}  # fmt: skip


def test20(c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10, beta: float) -> dict[str, Any]:
    test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
    cache: dict[Any, Any] = {}

    def stats(r: Run10) -> dict[str, Any]:
        x, _ = excess_over_market(r.months, r.net, r.mkt, beta)
        return summarise(r.months, x)

    r = run20(c, test_ps, moves, idea, cache)
    x, _ = excess_over_market(r.months, r.net, r.mkt, beta)
    main = summarise(r.months, x)
    r2 = run20(replace(c, cost_scale=2.0), test_ps, moves, idea, cache)
    _, b_test = excess_over_market(r.months, r.net, r.mkt)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    raw = summarise(r.months, r.net)
    worst = int(np.argmin(x))
    return {
        "n": N20,
        "beta": beta,
        "test": list(TEST10),
        **main,
        "monthly": [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)],
        "worst_period": [int(r.months[worst]), float(x[worst])],
        "skipped": r.skipped,
        "bar": ALPHA20,
        "passes": passes10(main, ALPHA20),
        "checks": {
            "double_costs": {k: stats(r2)[k] for k in keep},
            "2021_2023": {k: stats(window(r, 202101, 202312))[k] for k in keep},
            "2024_on": {k: stats(window(r, 202401, TEST10[1]))[k] for k in keep},
            "raw": {k: raw[k] for k in keep},
            "beta_seen_in_test_years": b_test,
        },
    }


def main(stage: str) -> None:
    OUT20.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    fno = {s for day in c.fut for s in day}
    idea = r19.make_idea(r19.value_by_symbol(c.days, fno))
    if stage == "fit":
        res = fit20(c, ps, moves, idea)
        save(OUT20 / "fit.json", res)
        save(OUT20 / "frozen.json", {"n": N20, "beta": res["beta"]})
        print(json.dumps(res, indent=1))
    elif stage == "test":
        frozen = json.loads((OUT20 / "frozen.json").read_text())
        if int(frozen["n"]) != N20:
            raise SystemExit("frozen rule differs from the plan")
        res = test20(c, ps, moves, idea, float(frozen["beta"]))
        save(OUT20 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
