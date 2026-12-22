"""Round 246: buying stock futures after news of a stock split or bonus issue (docs/round246_plan.md),
idea 336.

At each monthly expiry, the stock futures of shares with at least one GDELT article on the W whole UTC days before
whose web address reads as a split or bonus issue are bought in equal rupees from the
next close to the next expiry (round 120's event book), judged beyond the market. Data: the GDELT Project.

Usage: python r246.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from datetime import timedelta
from typing import Any

import numpy as np
import r10
import r120
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import to_date

OUT246 = ROOT / "results" / "round246"
DATA246 = ROOT / "data" / "gdelt246" / "split365_flags.tsv"
DATA246T = ROOT / "data" / "gdelt246" / "split365_flags_test.tsv"
N_TESTS246 = 336  # 335 tests to round 245, 1 idea here
ALPHA246 = 0.05 / N_TESTS246
FIT246 = (201607, 202012)
TEST246 = (202101, 202611)
WINDOWS = (180, 365)
BIG_LOSS = -0.25  # held shares with a period return below this are listed (plan: a description only)
r120.IDEAS["split"] = (1, 1)  # column 1 of the news rows, bought


def load_flags(lines: list[str]) -> r120.News:
    """Symbol -> (day, 1, 0, 0) rows in round 120's layout, from BigQuery's per-expiry flags (`t<TAB>SYM:age,...`):
    each flag is one real article dated age days before t, the latest in the 365 days before it."""
    out: r120.News = {}
    for line in lines:
        if not line.strip():
            continue
        t, flags = line.rstrip("\n").split("\t")
        d0 = to_date(int(t))
        for f in flags.split(","):
            s, age = f.rsplit(":", 1)
            day = d0 - timedelta(days=int(age))
            out.setdefault(s, []).append((day.year * 10000 + day.month * 100 + day.day, 1, 0, 0))
    return {s: sorted(set(v)) for s, v in out.items()}


def main(stage: str) -> None:
    OUT246.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    news = load_flags(DATA246.read_text().splitlines())
    if stage == "test":
        for sym, extra in load_flags(DATA246T.read_text().splitlines()).items():
            news[sym] = sorted(news.get(sym, []) + extra)
    moves = r10.stock_moves(c, ps)
    fit_ps = [p for p in ps if FIT246[0] <= p.month <= FIT246[1]]
    if stage == "check":
        res: dict[str, Any] = {}
        for w in WINDOWS:
            counts = [len([s for s in r120.flagged(news, 1, int(c.days[p.signal]), w)
                           if s in moves.ret.get(p.month, {})]) for p in fit_ps]  # fmt: skip
            share = sum(1 for n in counts if n >= r120.MIN_NAMES) / len(counts)
            res[f"W{w}"] = {"periods": len(counts), "median_names": float(np.median(counts)), "share_with_3": share,
                            "ok": share >= r120.MIN_PERIODS}  # fmt: skip
        res["passes_plan_check"] = res["W365"]["ok"]
        save(OUT246 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT246 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [w for w in WINDOWS if dc[f"W{w}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for w in grid:
            m, x, mk, skipped = r120.run(c, ps, moves, news, "split", w, *FIT246, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / len(m) <= r120.MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            big = [[p.month, sym, float(moves.ret[p.month][sym])] for p in fit_ps
                   for sym in r120.flagged(news, 1, int(c.days[p.signal]), w)
                   if moves.ret.get(p.month, {}).get(sym, 0.0) < BIG_LOSS]  # fmt: skip
            rows.append({"days": w, **s, "beta": beta, "skipped": skipped, "qualifies": qual, "monthly": monthly,
                         "big_losses": big})  # fmt: skip
            print(stage, w, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT246 / "gross.json", [{"days": r["days"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("days", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT246 / "fit.json", {"grid": rows})
        save(OUT246 / "frozen.json", {"split": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT246 / "frozen.json").read_text())["split"]
        if rule is None:
            raise SystemExit("nothing frozen")
        w, beta = int(rule["days"]), float(rule["beta"])
        m, x, mk, _ = r120.run(c, ps, moves, news, "split", w, *TEST246)
        _, x15, _, _ = r120.run(c, ps, moves, news, "split", w, *TEST246, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA246)
        monthly = [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]
        save(OUT246 / "test.json", {"rule": rule, **v, "monthly": monthly})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
