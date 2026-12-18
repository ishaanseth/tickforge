"""Round 42: buy the stock futures cheapest against their share, sell the dearest (docs/round42_plan.md).

Round 41's score with its sign reversed, chosen after round 41's fit, on round 10's machine. The frozen rule must also
make money in the test years on the futures' own prices.

Usage: python r42.py fit | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r10
import r41
from r3common import ROOT, Point, excess_over_market, save, summarise
from r10 import TEST10, Ctx10, Here, Idea10, Moves, Period10, contract, grid, price

OUT42 = ROOT / "results" / "round42"
N_TESTS42 = 106  # 105 tests in rounds 1 to 41 and the fund test, 1 idea here
ALPHA42 = 0.05 / N_TESTS42
LOW, HIGH = 0.60, 1.67  # a futures-only period growth outside these is a contract adjustment


def make_idea(closes: r41.Closes) -> Idea10:
    dear = r41.make_idea(closes).score

    def cheap(h: Here, sym: str, q: Point) -> float:
        return -dear(h, sym, q)

    return Idea10(cheap, grid(n=(10, 20)))


def futures_only(c: Ctx10, ps: list[Period10], moves: Moves) -> tuple[Moves, int]:
    """Each held stock's period return from its future's own prices at entry and exit; round 10's return where
    either price is missing or the growth is outside LOW to HIGH. Also the number of stocks given round 10's return."""
    out: dict[int, dict[str, float]] = {}
    kept = 0
    for p in ps:
        held = moves.ret.get(p.month, {})
        rets = {}
        for sym, r in held.items():
            a = price(contract(c.fut[p.entry].get(sym), p.expiry))
            b = price(contract(c.fut[p.exit].get(sym), p.expiry))
            g = b / a if math.isfinite(a) and math.isfinite(b) and a > 0 else math.nan
            if math.isfinite(g) and LOW <= g <= HIGH:
                rets[sym] = g - 1.0
            else:
                rets[sym] = r
                kept += 1
        out[p.month] = rets
    return Moves(out), kept


def setup42() -> tuple[Ctx10, list[Period10], Moves, dict[str, Idea10]]:
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    return c, ps, moves, {"cheap_basis": make_idea(r41.share_closes(c, ps))}


def passes42(main: dict[str, Any], fut_only: dict[str, Any]) -> bool:
    return bool(r10.passes10(main, ALPHA42) and fut_only["mean_month"] > 0)


def main(stage: str) -> None:
    OUT42.mkdir(parents=True, exist_ok=True)
    c, ps, moves, ideas = setup42()
    if stage == "fit":
        res = r10.fit10("cheap_basis", c, ps, moves, {}, ideas)
        save(OUT42 / "cheap_basis_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["n"], "n": fz["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                           "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT42 / "frozen.json", {"cheap_basis": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), r["skipped"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT42 / "frozen.json").read_text())["cheap_basis"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = r10.test10("cheap_basis", rule, c, ps, moves, ideas, ALPHA42)
        test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
        fo, kept = futures_only(c, test_ps, moves)
        r = r10.run10(c, test_ps, fo, ideas["cheap_basis"], {"n": rule["n"]})
        x, _ = excess_over_market(r.months, r.net, r.mkt, float(rule["beta"]))
        st = summarise(r.months, x)
        res["checks"]["futures_only"] = {**{k: st[k] for k in ("mean_month", "ann_return", "sharpe", "p_one_sided",
                                                                 "years_up", "years")},
                                         "round10_returns_used": kept}  # fmt: skip
        res["passes_round10"] = res["passes"]
        res["passes"] = passes42(res, st)
        res["monthly_futures_only"] = [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)]
        save(OUT42 / "cheap_basis_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
        print("monthly mean", float(np.mean([v for _, v in res["monthly"]])))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
