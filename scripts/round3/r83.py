"""Round 83: shares new to the F&O segment (docs/round83_plan.md), idea 164.

At each monthly expiry, sell in equal rupees the stock futures whose first F&O file day fell in the previous W
months, from the next close to the next expiry (round 10's periods, returns and costs), judged beyond the market.

Usage: python r83.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import longfo
import numpy as np
import r10
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r10 import Ctx10, Moves, Period10, side_cost10

OUT83 = ROOT / "results" / "round83"
N_TESTS83 = 164  # 163 tests to round 82, 1 idea here
ALPHA83 = 0.05 / N_TESTS83
FIRST_ENTRY = 20100301
FIT83 = (201007, 202012)
TEST83 = (202101, 202611)
MIN_NAMES = 3
MIN_PERIODS = 0.90
MAX_SKIP = 0.10
GRID83 = [{"months": w} for w in (3, 6)]


def entry_days(c: Ctx10) -> dict[str, int]:
    """Symbol -> day index of its first stock future, for symbols first seen on or after FIRST_ENTRY."""
    first: dict[str, int] = {}
    for i, day in enumerate(c.fut):
        for s in day:
            first.setdefault(s, i)
    return {s: i for s, i in first.items() if c.days[i] >= FIRST_ENTRY}


def months_back(d: int, w: int) -> int:
    y, m = divmod(d // 100, 100)
    m -= w
    while m < 1:
        m += 12
        y -= 1
    return (y * 100 + m) * 100 + d % 100


def entrants(c: Ctx10, ent: dict[str, int], p: Period10, w: int) -> list[str]:
    sig = int(c.days[p.signal])
    lo = months_back(sig, w)
    return sorted(s for s, i in ent.items() if i <= p.signal and c.days[i] > lo)


def run(c: Ctx10, ps: list[Period10], moves: Moves, ent: dict[str, int], w: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:  # fmt: skip
    """(months, short-book returns, market, periods skipped)."""
    cost = side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        held = moves.ret.get(p.month, {})
        names = [s for s in entrants(c, ent, p, w) if s in held]
        if len(names) < MIN_NAMES:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        rows.append((p.month, -float(np.mean([held[s] for s in names])) - cost, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def main(stage: str) -> None:
    OUT83.mkdir(parents=True, exist_ok=True)
    c = longfo.load_long()
    ps = r10.periods10(c)
    ent = entry_days(c)
    fit_ps = [p for p in ps if FIT83[0] <= p.month <= FIT83[1]]
    if stage == "check":
        res: dict[str, Any] = {"entrants": len(ent)}
        for w in (3, 6):
            counts = [len(entrants(c, ent, p, w)) for p in fit_ps]
            share = sum(1 for n in counts if n >= MIN_NAMES) / len(counts)
            res[f"W{w}"] = {"periods": len(counts), "median_entrants": float(np.median(counts)),
                            "share_with_3": share, "ok": share >= MIN_PERIODS}  # fmt: skip
        res["passes_plan_check"] = res["W6"]["ok"]
        save(OUT83 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT83 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [g for g in GRID83 if dc[f"W{g['months']}"]["ok"]]
    moves = r10.stock_moves(c, ps)
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in grid:
            m, x, mk, skipped = run(c, ps, moves, ent, g["months"], *FIT83, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            share = skipped / max(len(m), 1)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and share <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skipped, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]})  # fmt: skip
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped, round(beta, 3))
        if stage == "gross":
            save(OUT83 / "gross.json", [{"months": w["months"], "ann_return_before_costs": w["ann_return"],
                                         "t_nw": w["t_nw"]} for w in rows])  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("months", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT83 / "fit.json", {"grid": rows})
        save(OUT83 / "frozen.json", {"new_entrants": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT83 / "frozen.json").read_text())["new_entrants"]
        if rule is None:
            raise SystemExit("nothing frozen")
        w, beta = int(rule["months"]), float(rule["beta"])
        m, x, mk, _ = run(c, ps, moves, ent, w, *TEST83)
        _, x15, _, _ = run(replace(c), ps, moves, ent, w, *TEST83, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA83)
        out = {"rule": rule, **v, "monthly": [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]}
        save(OUT83 / "test.json", out)
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
