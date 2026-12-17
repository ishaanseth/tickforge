"""Round 16: betting against beta, held beta-neutral and tested once (docs/round16_plan.md).

Round 15's 60-day beta score and round 10's periods, stocks, returns and costs. Buy the 10 lowest-beta
stock futures and sell the 10 highest, with each side scaled to a shrunk beta of one (Frazzini and
Pedersen 2014), so the book holds about no market. One fixed rule, no grid.

Usage: python r16.py fit | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r15
from r3common import ROOT, Point, excess_over_market, qualifies, save, summarise
from r10 import FIT10, MAX_SKIP_FIT, TEST10, Ctx10, Idea10, Moves, Period10, Run10, passes10, window

OUT16 = ROOT / "results" / "round16"
N_TESTS16 = 78  # 77 tests in rounds 1 to 15 and the fund test, 1 rule here
ALPHA16 = 0.05 / N_TESTS16
RULE16: Point = {"window": 60, "n": 10}
SHRINK = 0.6  # weight on a stock's own beta; the rest goes to 1
FLOOR = 0.25  # a side's average shrunk beta is never taken below this
IDEA16 = Idea10(r15.beta, [RULE16], ("window",))
LABEL16 = "78. Betting against beta, beta-neutral"


def shrunk(score: float) -> float:
    """A stock's shrunk beta from round 15's score, which is minus its beta."""
    return SHRINK * -score + (1 - SHRINK)


def side_size(sc: dict[str, float], names: list[str]) -> float:
    """Rupees held per rupee of book on a side, so the side's average shrunk beta is one."""
    b = float(np.mean([shrunk(sc[s]) for s in names]))
    return 1.0 / max(b, FLOOR)


def run16(c: Ctx10, ps: list[Period10], moves: Moves, cache: dict[Any, Any] | None = None) -> tuple[Run10, np.ndarray]:
    """The book by period, and each period's long and short size (zeros when skipped)."""
    cost = r10.side_cost10(c.cost_scale)
    mk = r10.market_by_period(c, ps)
    rows, sizes, skipped = [], [], 0
    for p in ps:
        key = ("r16", p.month)
        sc = cache.get(key) if cache is not None else None
        if sc is None:
            sc = r10.scores(c, p, IDEA16, RULE16)
            if cache is not None:
                cache[key] = sc
        held = moves.ret.get(p.month, {})
        pick = r10.long_short10(sc, held, int(RULE16["n"]))
        if pick is None:
            skipped += 1
            rows.append((p.month, 0.0, 0.0, 0.0, mk[p.month]))
            sizes.append((0.0, 0.0))
            continue
        wl, ws = side_size(sc, pick[0]), side_size(sc, pick[1])
        lg = wl * (float(np.mean([held[s] for s in pick[0]])) - cost)
        sh = ws * (-float(np.mean([held[s] for s in pick[1]])) - cost)
        rows.append((p.month, lg + sh, lg, sh, mk[p.month]))
        sizes.append((wl, ws))
    a = np.array(rows, dtype=np.float64).reshape(-1, 5)
    run = Run10(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], skipped)
    return run, np.array(sizes, dtype=np.float64).reshape(-1, 2)


def mean_sizes(sizes: np.ndarray) -> dict[str, float]:
    k = sizes[:, 0] > 0
    return {"long": float(sizes[k, 0].mean()) if k.any() else 0.0,
            "short": float(sizes[k, 1].mean()) if k.any() else 0.0}  # fmt: skip


def fit16(c: Ctx10, ps: list[Period10], moves: Moves) -> dict[str, Any]:
    """The fit years, as a description only (the rule was chosen after seeing them), and the frozen beta."""
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    r, sizes = run16(c, fit_ps, moves)
    x, b = excess_over_market(r.months, r.net, r.mkt)
    st = summarise(r.months, x)
    share = r.skipped / max(len(fit_ps), 1)
    keep = ("ann_return", "sharpe", "t_nw", "years_up", "years")
    return {"rule": RULE16, "fit": list(FIT10), **st, "beta": b, "skipped": r.skipped, "skipped_share": share,
            "would_qualify": bool(qualifies(st) and share <= MAX_SKIP_FIT), "sizes": mean_sizes(sizes),
            "raw": {k: summarise(r.months, r.net)[k] for k in keep}}  # fmt: skip


def test16(c: Ctx10, ps: list[Period10], moves: Moves, beta: float) -> dict[str, Any]:
    test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
    cache: dict[Any, Any] = {}

    def stats(r: Run10) -> dict[str, Any]:
        x, _ = excess_over_market(r.months, r.net, r.mkt, beta)
        return summarise(r.months, x)

    r, sizes = run16(c, test_ps, moves, cache)
    x, _ = excess_over_market(r.months, r.net, r.mkt, beta)
    main = summarise(r.months, x)
    r2, _ = run16(replace(c, cost_scale=2.0), test_ps, moves, cache)
    _, b_test = excess_over_market(r.months, r.net, r.mkt)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    raw = summarise(r.months, r.net)
    worst = int(np.argmin(x))
    return {
        "rule": RULE16,
        "beta": beta,
        "test": list(TEST10),
        **main,
        "monthly": [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)],
        "worst_period": [int(r.months[worst]), float(x[worst])],
        "skipped": r.skipped,
        "bar": ALPHA16,
        "passes": passes10(main, ALPHA16),
        "checks": {
            "double_costs": {k: stats(r2)[k] for k in keep},
            "2021_2023": {k: stats(window(r, 202101, 202312))[k] for k in keep},
            "2024_on": {k: stats(window(r, 202401, TEST10[1]))[k] for k in keep},
            "raw": {k: raw[k] for k in keep},
            "beta_seen_in_test_years": b_test,
            "sizes": mean_sizes(sizes),
        },
    }


def main(stage: str) -> None:
    OUT16.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    if stage == "fit":
        res = fit16(c, ps, moves)
        save(OUT16 / "fit.json", res)
        frozen = {**RULE16, "beta": res["beta"]}
        save(OUT16 / "frozen.json", frozen)
        print(json.dumps({k: v for k, v in res.items() if k != "sizes"}, indent=1), res["sizes"])
    elif stage == "test":
        frozen = json.loads((OUT16 / "frozen.json").read_text())
        if {k: frozen[k] for k in RULE16} != RULE16:
            raise SystemExit("frozen rule differs from the plan")
        res = test16(c, ps, moves, float(frozen["beta"]))
        save(OUT16 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
