"""Round 123: selling straddles where option buyers have kept losing (docs/round123_plan.md), idea 213.

Round 12's short hedged straddles on the K stocks of its universe whose straddles, bought and hedged before costs,
returned least on average over periods i-12 to i-2 (Heston, Jones, Khorram, Li and Mo 2023, short side only).

Usage: python r123.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r10
import r12
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r10 import Period10
from r12 import Costs, Row, Run12

OUT123 = ROOT / "results" / "round123"
N_TESTS123 = 213  # 212 tests to round 122, 1 idea here
ALPHA123 = 0.05 / N_TESTS123
FIT123 = (201707, 202012)
TEST123 = (202101, 202611)
FIRST_LAG, LAST_LAG, MIN_PAST = 2, 12, 8
MIN_PERIODS = 0.90
MAX_SKIP = 0.10
KS = (10, 20)


def past_score(gross: Run12, ps: list[Period10], i: int, sym: str) -> float:
    """Mean of the stock's long-straddle returns before costs over periods i-LAST_LAG to i-FIRST_LAG."""
    vals = []
    for j in range(max(0, i - LAST_LAG), i - FIRST_LAG + 1):
        t = gross.trade(sym, ps[j], True)
        if t is not None and math.isfinite(t.ret):
            vals.append(-t.ret)  # a long straddle earns what the short one loses
    return float(np.mean(vals)) if len(vals) >= MIN_PAST else math.nan


def scores(gross: Run12, ps: list[Period10], i: int) -> list[tuple[float, str]]:
    out = []
    for s in r12.universe(gross.c, ps[i]):
        v = past_score(gross, ps, i, s)
        if math.isfinite(v):
            out.append((v, s))
    return sorted(out)


def book(r: Run12, gross: Run12, ps: list[Period10], i: int, k: int) -> Row | None:
    chosen = [s for _, s in scores(gross, ps, i)[:k]]
    return r12._short_book(r, ps[i], chosen, k)


def run(r: Run12, gross: Run12, ps: list[Period10], k: int, lo: int, hi: int) -> tuple[np.ndarray, ...]:
    """(months, net, market, legs, hedge) and the number of periods skipped as the last item."""
    mk = r10.market_by_period(r.c, ps)
    rows, skipped = [], 0
    for i, p in enumerate(ps):
        if not lo <= p.month <= hi:
            continue
        row = book(r, gross, ps, i, k)
        if row is None:
            skipped += 1
            row = Row(p.month, 0.0, 0.0, 0.0, 0.0, 0.0, 0)
        rows.append((p.month, row.net, mk[p.month], row.legs, row.hedge))
    a = np.array(rows, dtype=np.float64).reshape(-1, 5)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], np.array([skipped])


def main(stage: str) -> None:
    OUT123.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r12.periods12(c)
    bk = r12.load_book(c, ps)
    gross = Run12(c, bk, Costs(0.0), {})
    if stage == "check":
        fit_i = [i for i, p in enumerate(ps) if FIT123[0] <= p.month <= FIT123[1]]
        counts = [len(scores(gross, ps, i)) for i in fit_i]
        res: dict[str, Any] = {"periods": len(fit_i), "median_scored": float(np.median(counts)),
                               "min_scored": int(min(counts))}  # fmt: skip
        for k in KS:
            share = sum(1 for n in counts if n >= 2 * k) / len(counts)
            res[f"K{k}"] = {"share_with_2k": share, "ok": share >= MIN_PERIODS}
        res["passes_plan_check"] = any(res[f"K{k}"]["ok"] for k in KS)
        save(OUT123 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT123 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [k for k in KS if dc[f"K{k}"]["ok"]]
    if stage in ("fit", "gross"):
        r = Run12(c, bk, Costs(0.0 if stage == "gross" else 1.0), {})
        rows = []
        for k in grid:
            m, x, mk, legs, hedge, sk = run(r, gross, ps, k, *FIT123)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            skipped = int(sk[0])
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / max(len(m), 1) <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({"k": k, **s, "beta": beta, "raw_ann_return": float(x.mean() * 12), "skipped": skipped,
                         "legs_a_year": float(legs.mean() * 12), "hedge_a_year": float(hedge.mean() * 12),
                         "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, k, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped)
        if stage == "gross":
            save(OUT123 / "gross.json", [{"k": w["k"], "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                         for w in rows])  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("k", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT123 / "fit.json", {"grid": rows})
        save(OUT123 / "frozen.json", {"option_momentum": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT123 / "frozen.json").read_text())["option_momentum"]
        if rule is None:
            raise SystemExit("nothing frozen")
        k, beta = int(rule["k"]), float(rule["beta"])
        m, x, mk, *_ = run(Run12(c, bk, Costs(1.0), {}), gross, ps, k, *TEST123)
        _, x15, *_ = run(Run12(c, bk, Costs(1.5), {}), gross, ps, k, *TEST123)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA123)
        monthly = [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]
        save(OUT123 / "test.json", {"rule": rule, **v, "monthly": monthly})
        print({kk: v[kk] for kk in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
