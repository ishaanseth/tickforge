"""Round 121: buying stock futures after a large one-month fall (docs/round121_plan.md), idea 210.

At each monthly expiry, the stock futures whose period return was -20% or worse in any of the last H periods (with no
such fall in the 6 periods before that event) are bought in equal rupees from the next close to the next expiry
(round 83's event book on round 10's context), judged beyond the market.

Usage: python r121.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r10
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r10 import Ctx10, Moves, Period10, side_cost10

OUT121 = ROOT / "results" / "round121"
N_TESTS121 = 210  # 209 tests to round 120, 1 idea here
ALPHA121 = 0.05 / N_TESTS121
FIT121 = (201607, 202012)
TEST121 = (202101, 202611)
FALL = -0.20
QUIET = 6
MIN_NAMES = 3
MIN_PERIODS = 0.90
MAX_SKIP = 0.10
HOLDS = (1, 3, 6)


def events(months: list[int], rets: dict[int, dict[str, float]]) -> dict[int, list[str]]:
    """Period month -> shares whose return in that period was FALL or worse, with no such fall in the QUIET before."""
    out: dict[int, list[str]] = {}
    for i, m in enumerate(months):
        before = months[max(0, i - QUIET) : i]
        hit = []
        for s, r in rets.get(m, {}).items():
            if r <= FALL and not any(rets.get(b, {}).get(s, 0.0) <= FALL for b in before):
                hit.append(s)
        out[m] = sorted(hit)
    return out


def held(months: list[int], ev: dict[int, list[str]], i: int, h: int) -> list[str]:
    """Shares to hold in period i: events in the h periods that ended at period i's signal (periods i-h to i-1)."""
    names: set[str] = set()
    for m in months[max(0, i - h) : i]:
        names.update(ev[m])
    return sorted(names)


def run(c: Ctx10, ps: list[Period10], moves: Moves, h: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:  # fmt: skip
    """(months, book returns, market, periods skipped)."""
    months = [p.month for p in ps]
    ev = events(months, moves.ret)
    cost = side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for i, p in enumerate(ps):
        if not lo <= p.month <= hi:
            continue
        now = moves.ret.get(p.month, {})
        names = [s for s in held(months, ev, i, h) if s in now]
        if len(names) < MIN_NAMES:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        rows.append((p.month, float(np.mean([now[s] for s in names])) - cost, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def main(stage: str) -> None:
    OUT121.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    months = [p.month for p in ps]
    if stage == "check":
        ev = events(months, moves.ret)
        res: dict[str, Any] = {}
        for h in HOLDS:
            counts = [len([s for s in held(months, ev, i, h) if s in moves.ret.get(p.month, {})])
                      for i, p in enumerate(ps) if FIT121[0] <= p.month <= FIT121[1]]  # fmt: skip
            share = sum(1 for n in counts if n >= MIN_NAMES) / len(counts)
            res[f"H{h}"] = {"periods": len(counts), "median_names": float(np.median(counts)), "share_with_3": share,
                            "ok": share >= MIN_PERIODS}  # fmt: skip
        res["events_fit"] = sum(len(ev[m]) for m in months if FIT121[0] <= m <= FIT121[1])
        res["passes_plan_check"] = res["H6"]["ok"]
        save(OUT121 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT121 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [h for h in HOLDS if dc[f"H{h}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for h in grid:
            m, x, mk, skipped = run(c, ps, moves, h, *FIT121, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / max(len(m), 1) <= MAX_SKIP)
            rows.append({"hold": h, **s, "beta": beta, "skipped": skipped, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]})  # fmt: skip
            print(h, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped, round(beta, 2))
        if stage == "gross":
            save(OUT121 / "gross.json", [{"hold": r["hold"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT121 / "fit.json", {"grid": rows})
        save(OUT121 / "frozen.json", {"big_fall": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT121 / "frozen.json").read_text())["big_fall"]
        if rule is None:
            raise SystemExit("nothing frozen")
        h, beta = int(rule["hold"]), float(rule["beta"])
        m, x, mk, _ = run(c, ps, moves, h, *TEST121)
        _, x15, _, _ = run(c, ps, moves, h, *TEST121, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA121)
        out = {"rule": rule, **v, "monthly": [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]}
        save(OUT121 / "test.json", out)
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
