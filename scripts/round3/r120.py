"""Round 120: promoter deals and buybacks in the news (docs/round120_plan.md), ideas 207 to 209.

At each monthly expiry, the stock futures of shares with at least one GDELT article of the idea's kind (read from the
article's web address) on the W whole UTC days before are bought (promoter buying, buyback) or sold (promoter selling
or pledging) in equal rupees, from the next close to the next expiry (round 83's event book on round 10's
context), judged beyond the market. Data: the GDELT Project.

Usage: python r120.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r10
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import to_date
from r10 import Ctx10, Moves, Period10, side_cost10

OUT120 = ROOT / "results" / "round120"
DATA120 = ROOT / "data" / "gdelt120" / "corporate.tsv"
# 2021 on, pulled after the fit for the frozen idea only (rows with a promoter-selling article; other columns partial)
DATA120T = ROOT / "data" / "gdelt120" / "corporate_test.tsv"
N_TESTS120 = 209  # 206 tests to round 119, 3 ideas here
ALPHA120 = 0.05 / N_TESTS120
FIT120 = (201607, 202012)  # round 10's context; see the plan's note on the data
TEST120 = (202101, 202611)
MIN_NAMES = 3
MIN_PERIODS = 0.90
MAX_SKIP = 0.10
WINDOWS = (30, 60)
# idea -> (column in the file after the day, side: +1 buy, -1 sell)
IDEAS = {"promoter_buying": (1, 1), "buyback": (2, 1), "promoter_selling": (3, -1)}

News = dict[str, list[tuple[int, int, int, int]]]


def load_news(lines: list[str]) -> News:
    out: News = {}
    for line in lines:
        if not line.strip():
            continue
        s, days = line.rstrip("\n").split("\t")
        rows = []
        for x in days.split(","):
            d, a, b, c = (int(v) for v in x.split(":"))
            rows.append((d, a, b, c))
        out[s] = rows
    return out


def flagged(news: News, col: int, day: int, w: int) -> list[str]:
    """Symbols with at least one article of the kind on whole UTC days 1 to w before the day."""
    d0 = to_date(day)
    out = []
    for s, rows in news.items():
        for row in rows:
            age = (d0 - to_date(row[0])).days
            if 1 <= age <= w and row[col] > 0:
                out.append(s)
                break
    return sorted(out)


def run(c: Ctx10, ps: list[Period10], moves: Moves, news: News, idea: str, w: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:  # fmt: skip
    """(months, book returns, market, periods skipped)."""
    col, side = IDEAS[idea]
    cost = side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        held = moves.ret.get(p.month, {})
        names = [s for s in flagged(news, col, int(c.days[p.signal]), w) if s in held]
        if len(names) < MIN_NAMES:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        rows.append((p.month, side * float(np.mean([held[s] for s in names])) - cost, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def main(stage: str) -> None:
    OUT120.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    news = load_news(DATA120.read_text().splitlines())
    if stage == "test":
        for sym, extra in load_news(DATA120T.read_text().splitlines()).items():
            news[sym] = sorted(news.get(sym, []) + extra)
    moves = r10.stock_moves(c, ps)
    fit_ps = [p for p in ps if FIT120[0] <= p.month <= FIT120[1]]
    if stage == "check":
        res: dict[str, Any] = {}
        for idea, (col, _) in IDEAS.items():
            res[idea] = {}
            for w in WINDOWS:
                counts = [len([s for s in flagged(news, col, int(c.days[p.signal]), w)
                               if s in moves.ret.get(p.month, {})]) for p in fit_ps]  # fmt: skip
                share = sum(1 for n in counts if n >= MIN_NAMES) / len(counts)
                res[idea][f"W{w}"] = {"periods": len(counts), "median_names": float(np.median(counts)),
                                      "share_with_3": share, "ok": share >= MIN_PERIODS}  # fmt: skip
            res[idea]["passes_plan_check"] = res[idea]["W60"]["ok"]
        save(OUT120 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT120 / "data_check.json").read_text())
    grid = [(i, w) for i in IDEAS if dc[i]["passes_plan_check"] for w in WINDOWS if dc[i][f"W{w}"]["ok"]]
    if not grid:
        raise SystemExit("the data check failed for every idea, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for idea, w in grid:
            m, x, mk, skipped = run(c, ps, moves, news, idea, w, *FIT120, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            share = skipped / max(len(m), 1)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and share <= MAX_SKIP)
            rows.append({"idea": idea, "days": w, **s, "beta": beta, "skipped": skipped, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]})  # fmt: skip
            print(idea, w, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped)
        if stage == "gross":
            save(OUT120 / "gross.json", [{"idea": r["idea"], "days": r["days"], "ann_return_before_costs":
                                          r["ann_return"], "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        frozen: dict[str, Any] = {}
        for idea in IDEAS:
            best = max((r for r in rows if r["idea"] == idea and r["qualifies"]), key=lambda r: r["sharpe"],
                       default=None)  # fmt: skip
            frozen[idea] = None if best is None else {k: best[k] for k in ("days", "beta", "sharpe", "t_nw",
                                                                             "ann_return")}  # fmt: skip
        save(OUT120 / "fit.json", {"grid": rows})
        save(OUT120 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        frozen = json.loads((OUT120 / "frozen.json").read_text())
        out = {}
        for idea, rule in frozen.items():
            if rule is None:
                continue
            w, beta = int(rule["days"]), float(rule["beta"])
            m, x, mk, _ = run(c, ps, moves, news, idea, w, *TEST120)
            _, x15, _, _ = run(c, ps, moves, news, idea, w, *TEST120, scale=1.5)
            v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA120)
            out[idea] = {"rule": rule, **v,
                         "monthly": [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]}  # fmt: skip
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        if not out:
            raise SystemExit("nothing frozen")
        save(OUT120 / "test.json", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
