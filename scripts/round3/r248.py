"""Round 248: selling stock straddles only outside results months (docs/round248_plan.md), idea 338.

Round 12's short delta-hedged straddles on the 50 stocks with the most option open interest, after dropping the shares
whose results round 225 predicts inside the period (a GDELT results day d predicts a result at d + L days).
Data: the GDELT Project.

Usage: python r248.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r10
import r12
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r10 import Period10
from r12 import Costs, Idea12, Point, Row, Run12
from r225 import DATA225, DATA225T, Days, due, quarter, read_days, results_days

OUT248 = ROOT / "results" / "round248"
N_TESTS248 = 338  # 337 tests to round 247, 1 idea here
ALPHA248 = 0.05 / N_TESTS248
FIT248 = (201704, 202012)
TEST248 = (202101, 202611)
LAGS = (364, 91)
K = 50
MAX_FLAT = 0.10


def book_for(days: Days) -> Idea12:
    def outside(r: Run12, p: Period10, q: Point) -> Row | None:
        skip = set(due(days, int(q["lag"]), int(r.c.days[p.entry]), int(r.c.days[p.exit])))
        names = [s for s in r12.universe(r.c, p) if s not in skip][:K]
        return r12._short_book(r, p, names, K)

    return Idea12(outside, r12.grid(lag=LAGS))


def plain() -> Idea12:
    return Idea12(r12.short_straddles, r12.grid(k=(K,)))


def main(stage: str) -> None:
    OUT248.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r12.periods12(c)
    days = results_days(DATA225.read_text().splitlines())
    if stage == "test":
        for sym, extra in read_days(DATA225T.read_text().splitlines()).items():
            qs = {quarter(d) for d in extra}
            days[sym] = sorted({d for d in days.get(sym, []) if quarter(d) not in qs} | set(extra))
    run = Run12(c, r12.load_book(c, ps), Costs(), {})
    idea = book_for(days)
    fps = r12.window(ps, *FIT248)
    if stage == "check":
        res: dict[str, Any] = {"fit_periods": len(fps)}
        for q in idea.grid:
            out = r12.run_idea(run, fps, idea, q)
            res[f"L{q['lag']}"] = {"flat": out.skipped, "flat_share": out.skipped / len(fps),
                                   "ok": out.skipped / len(fps) <= MAX_FLAT}  # fmt: skip
        res["passes_plan_check"] = any(res[f"L{lag}"]["ok"] for lag in LAGS)
        save(OUT248 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT248 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [q for q in idea.grid if dc[f"L{q['lag']}"]["ok"]]
    if stage in ("fit", "gross"):
        r = run if stage == "fit" else Run12(c, run.book, Costs(0.0), {})
        rows = []
        for q in grid:
            out = r12.run_idea(r, fps, idea, q)
            x, beta = excess_over_market(out.months, out.net, out.mkt)
            s = summarise(out.months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and out.skipped / len(fps) <= MAX_FLAT)
            rows.append({"lag": q["lag"], **s, "beta": beta, "skipped": out.skipped, "qualifies": qual})
            print(stage, q["lag"], round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  out.skipped, round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT248 / "gross.json", [{"lag": x["lag"], "ann_return_before_costs": x["ann_return"],
                                          "t_nw": x["t_nw"]} for x in rows])  # fmt: skip
            return
        base = r12.run_idea(run, fps, plain(), {"k": K})
        bx, bb = excess_over_market(base.months, base.net, base.mkt)
        bs = summarise(base.months, bx)
        baseline = {"ann_return": bs["ann_return"], "t_nw": bs["t_nw"], "beta": bb}
        print("round 12's book on the same window", baseline)
        best = max((x for x in rows if x["qualifies"]), key=lambda x: x["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("lag", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT248 / "fit.json", {"grid": rows, "round12_same_window": baseline})
        save(OUT248 / "frozen.json", {"outside": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT248 / "frozen.json").read_text())["outside"]
        if rule is None:
            raise SystemExit("nothing frozen")
        q, beta = {"lag": int(rule["lag"])}, float(rule["beta"])
        tps = r12.window(ps, *TEST248)
        out = r12.run_idea(run, tps, idea, q)
        out15 = r12.run_idea(Run12(c, run.book, Costs(1.5), {}), tps, idea, q)
        x, _ = excess_over_market(out.months, out.net, out.mkt, beta)
        x15, _ = excess_over_market(out15.months, out15.net, out15.mkt, beta)
        v = judge(out.months, x, x15, ALPHA248)
        save(OUT248 / "test.json", {"rule": rule, **v, "monthly": [[int(a), float(b)] for a, b in
                                                                   zip(out.months, x, strict=True)]})  # fmt: skip
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
