"""Round 129: buying after brokers' upgrades (docs/round129_plan.md), idea 219.

At each monthly expiry, buy the stock futures of shares with an upgrade article (round 128's news) in the last W days
and no downgrade, from the next close to the next expiry, judged beyond the market. Data: the GDELT Project.

Usage: python r129.py check | fit | gross | test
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
from r120 import News
from r128 import DATA128, DATA128T, load_brokers, sides

OUT129 = ROOT / "results" / "round129"
N_TESTS129 = 219  # 218 tests to round 128, 1 idea here
ALPHA129 = 0.05 / N_TESTS129
FIT129 = (201607, 202012)
TEST129 = (202101, 202611)
WINDOWS = (30, 60)
MIN_NAMES = 3
MIN_PERIODS = 0.90
MAX_SKIP = 0.10


def run(c: Ctx10, ps: list[Period10], moves: Moves, news: News, w: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:  # fmt: skip
    cost = side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        held = moves.ret.get(p.month, {})
        names = [s for s in sides(news, int(c.days[p.signal]), w)[0] if s in held]
        if len(names) < MIN_NAMES:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        rows.append((p.month, float(np.mean([held[s] for s in names])) - cost, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def main(stage: str) -> None:
    OUT129.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    news = load_brokers(DATA128.read_text().splitlines())
    if stage == "test":
        for sym, extra in load_brokers(DATA128T.read_text().splitlines()).items():
            news[sym] = sorted(news.get(sym, []) + extra)
    moves = r10.stock_moves(c, ps)
    fit_ps = [p for p in ps if FIT129[0] <= p.month <= FIT129[1]]
    if stage == "check":
        res: dict[str, Any] = {}
        for w in WINDOWS:
            counts = [len([s for s in sides(news, int(c.days[p.signal]), w)[0] if s in moves.ret.get(p.month, {})])
                      for p in fit_ps]  # fmt: skip
            share = sum(1 for n in counts if n >= MIN_NAMES) / len(counts)
            res[f"W{w}"] = {"periods": len(counts), "median_names": float(np.median(counts)), "share_with_3": share,
                            "ok": share >= MIN_PERIODS}  # fmt: skip
        res["passes_plan_check"] = res["W60"]["ok"]
        save(OUT129 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT129 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [w for w in WINDOWS if dc[f"W{w}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for w in grid:
            m, x, mk, skipped = run(c, ps, moves, news, w, *FIT129, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / len(m) <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({"days": w, **s, "beta": beta, "skipped": skipped, "qualifies": qual, "monthly": monthly})
            print(stage, w, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT129 / "gross.json", [{"days": r["days"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("days", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT129 / "fit.json", {"grid": rows})
        save(OUT129 / "frozen.json", {"upgrades": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT129 / "frozen.json").read_text())["upgrades"]
        if rule is None:
            raise SystemExit("nothing frozen")
        w, beta = int(rule["days"]), float(rule["beta"])
        m, x, mk, _ = run(c, ps, moves, news, w, *TEST129)
        _, x15, _, _ = run(c, ps, moves, news, w, *TEST129, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA129)
        monthly = [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]
        save(OUT129 / "test.json", {"rule": rule, **v, "monthly": monthly})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
