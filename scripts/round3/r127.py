"""Round 127: order wins in the news (docs/round127_plan.md), idea 217.

At each monthly expiry, the stock futures of shares with at least one GDELT article on the W whole UTC days before
whose web address reads as an order or contract win are bought in equal rupees from the next close to the next
expiry (round 120's event book), judged beyond the market. Data: the GDELT Project.

Usage: python r127.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r10
import r120
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise

OUT127 = ROOT / "results" / "round127"
DATA127 = ROOT / "data" / "gdelt127" / "orders.tsv"
DATA127T = ROOT / "data" / "gdelt127" / "orders_test.tsv"
N_TESTS127 = 217  # 216 tests to round 126, 1 idea here
ALPHA127 = 0.05 / N_TESTS127
FIT127 = (201607, 202012)
TEST127 = (202101, 202611)
WINDOWS = (30, 60)
r120.IDEAS["order_wins"] = (1, 1)  # column 1 of the news rows, bought


def load_orders(lines: list[str]) -> r120.News:
    """Symbol -> (day, articles, 0, 0) rows, in round 120's layout."""
    out: r120.News = {}
    for line in lines:
        if not line.strip():
            continue
        s, days = line.rstrip("\n").split("\t")
        out[s] = [(int(d), int(n), 0, 0) for d, n in (x.split(":") for x in days.split(","))]
    return out


def main(stage: str) -> None:
    OUT127.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    news = load_orders(DATA127.read_text().splitlines())
    if stage == "test":
        for sym, extra in load_orders(DATA127T.read_text().splitlines()).items():
            news[sym] = sorted(news.get(sym, []) + extra)
    moves = r10.stock_moves(c, ps)
    fit_ps = [p for p in ps if FIT127[0] <= p.month <= FIT127[1]]
    if stage == "check":
        res: dict[str, Any] = {}
        for w in WINDOWS:
            counts = [len([s for s in r120.flagged(news, 1, int(c.days[p.signal]), w)
                           if s in moves.ret.get(p.month, {})]) for p in fit_ps]  # fmt: skip
            share = sum(1 for n in counts if n >= r120.MIN_NAMES) / len(counts)
            res[f"W{w}"] = {"periods": len(counts), "median_names": float(np.median(counts)), "share_with_3": share,
                            "ok": share >= r120.MIN_PERIODS}  # fmt: skip
        res["passes_plan_check"] = res["W60"]["ok"]
        save(OUT127 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT127 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [w for w in WINDOWS if dc[f"W{w}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for w in grid:
            m, x, mk, skipped = r120.run(c, ps, moves, news, "order_wins", w, *FIT127, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / len(m) <= r120.MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({"days": w, **s, "beta": beta, "skipped": skipped, "qualifies": qual, "monthly": monthly})
            print(stage, w, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT127 / "gross.json", [{"days": r["days"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("days", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT127 / "fit.json", {"grid": rows})
        save(OUT127 / "frozen.json", {"order_wins": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT127 / "frozen.json").read_text())["order_wins"]
        if rule is None:
            raise SystemExit("nothing frozen")
        w, beta = int(rule["days"]), float(rule["beta"])
        m, x, mk, _ = r120.run(c, ps, moves, news, "order_wins", w, *TEST127)
        _, x15, _, _ = r120.run(c, ps, moves, news, "order_wins", w, *TEST127, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA127)
        monthly = [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]
        save(OUT127 / "test.json", {"rule": rule, **v, "monthly": monthly})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
