"""Round 128: brokers' upgrades and downgrades in the news (docs/round128_plan.md), idea 218.

At each monthly expiry, buy the stock futures of shares with an upgrade article in the last W days and no downgrade,
and sell those with a downgrade and no upgrade, from the next close to the next expiry, judged beyond the market.
Data: the GDELT Project.

Usage: python r128.py check | fit | gross | test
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
from r120 import News, flagged

OUT128 = ROOT / "results" / "round128"
DATA128 = ROOT / "data" / "gdelt128" / "brokers.tsv"
DATA128T = ROOT / "data" / "gdelt128" / "brokers_test.tsv"
N_TESTS128 = 218  # 217 tests to round 127, 1 idea here
ALPHA128 = 0.05 / N_TESTS128
FIT128 = (201607, 202012)
TEST128 = (202101, 202611)
WINDOWS = (30, 60)
MIN_NAMES = 3
MIN_PERIODS = 0.90
MAX_SKIP = 0.10


def load_brokers(lines: list[str]) -> News:
    """Symbol -> (day, upgrades, downgrades, 0) rows, in round 120's layout."""
    out: News = {}
    for line in lines:
        if not line.strip():
            continue
        s, days = line.rstrip("\n").split("\t")
        rows = []
        for x in days.split(","):
            d, u, n = (int(v) for v in x.split(":"))
            rows.append((d, u, n, 0))
        out[s] = rows
    return out


def sides(news: News, day: int, w: int) -> tuple[list[str], list[str]]:
    """(upgraded and not downgraded, downgraded and not upgraded) over whole UTC days 1 to w before the day."""
    up, dn = set(flagged(news, 1, day, w)), set(flagged(news, 2, day, w))
    return sorted(up - dn), sorted(dn - up)


def run(c: Ctx10, ps: list[Period10], moves: Moves, news: News, w: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:  # fmt: skip
    cost = 2 * side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        held = moves.ret.get(p.month, {})
        up, dn = sides(news, int(c.days[p.signal]), w)
        longs, shorts = [s for s in up if s in held], [s for s in dn if s in held]
        if len(longs) < MIN_NAMES or len(shorts) < MIN_NAMES:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        x = float(np.mean([held[s] for s in longs])) - float(np.mean([held[s] for s in shorts])) - cost
        rows.append((p.month, x, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def main(stage: str) -> None:
    OUT128.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    news = load_brokers(DATA128.read_text().splitlines())
    if stage == "test":
        for sym, extra in load_brokers(DATA128T.read_text().splitlines()).items():
            news[sym] = sorted(news.get(sym, []) + extra)
    moves = r10.stock_moves(c, ps)
    fit_ps = [p for p in ps if FIT128[0] <= p.month <= FIT128[1]]
    if stage == "check":
        res: dict[str, Any] = {}
        for w in WINDOWS:
            both = []
            for p in fit_ps:
                held = moves.ret.get(p.month, {})
                up, dn = sides(news, int(c.days[p.signal]), w)
                both.append((len([s for s in up if s in held]), len([s for s in dn if s in held])))
            share = sum(1 for a, b in both if a >= MIN_NAMES and b >= MIN_NAMES) / len(both)
            res[f"W{w}"] = {"periods": len(both), "median_up": float(np.median([a for a, _ in both])),
                            "median_down": float(np.median([b for _, b in both])), "share_with_3_each": share,
                            "ok": share >= MIN_PERIODS}  # fmt: skip
        res["passes_plan_check"] = res["W60"]["ok"]
        save(OUT128 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT128 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [w for w in WINDOWS if dc[f"W{w}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for w in grid:
            m, x, mk, skipped = run(c, ps, moves, news, w, *FIT128, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / len(m) <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({"days": w, **s, "beta": beta, "skipped": skipped, "qualifies": qual, "monthly": monthly})
            print(stage, w, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT128 / "gross.json", [{"days": r["days"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("days", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT128 / "fit.json", {"grid": rows})
        save(OUT128 / "frozen.json", {"brokers": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT128 / "frozen.json").read_text())["brokers"]
        if rule is None:
            raise SystemExit("nothing frozen")
        w, beta = int(rule["days"]), float(rule["beta"])
        m, x, mk, _ = run(c, ps, moves, news, w, *TEST128)
        _, x15, _, _ = run(c, ps, moves, news, w, *TEST128, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA128)
        monthly = [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]
        save(OUT128 / "test.json", {"rule": rule, **v, "monthly": monthly})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
