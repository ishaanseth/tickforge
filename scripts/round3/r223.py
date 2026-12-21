"""Round 223: the Nifty skew premium, three months at a time (docs/round223_plan.md), idea 313.

At the close after each March, June, September and December monthly expiry, sell the Nifty put nearest the index
times (1 - x) and buy the call nearest the index times (1 + x) on the monthly expiry three months later, held to that
expiry with round 7's prices, costs and settlement; judged beyond the market with the fit-year beta.

Usage: python r223.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r7
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import CARRY

OUT223 = ROOT / "results" / "round223"
N_TESTS223 = 313  # 312 tests to round 222, 1 idea here
ALPHA223 = 0.05 / N_TESTS223
FIT223 = (200903, 202012)
TEST223 = (202103, 202609)
MAX_SKIP = 0.10
GRID223 = [{"x": 0.03}, {"x": 0.05}, {"x": 0.07}]


QUARTER_ENDS = (3, 6, 9, 12)


def risk_reversal(c: r7.Ctx, p: r7.Period, target: r7.Period, x: float) -> float | None:
    """Sell the put near spot*(1-x), buy the call near spot*(1+x) on target's expiry; per rupee, after costs."""
    opts = c.book.get(int(c.m.dates[p.entry]))
    if opts is None:
        return None
    ch = r7.chain(opts, target.month)
    if not ch:
        return None
    spot, settle = float(c.m.close[p.entry]), float(c.m.close[target.expiry])
    put, call = r7.nearest(ch, "PE", spot * (1 - x)), r7.nearest(ch, "CE", spot * (1 + x))
    if put is None or call is None or put.strike >= spot or call.strike <= spot:
        return None
    return r7.legs_pnl([(put, "sell"), (call, "buy")], settle, c.scale) / spot


def run(c: r7.Ctx, x: float, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, int, int]:
    """(target expiry months, returns, Nifty futures excess, quarters skipped, quarters in the window)."""
    months, r, mk, skipped, n = [], [], [], 0, 0
    ps = r7.periods(c.m, "after")
    for i in range(len(ps) - 2):
        p, target = ps[i], ps[i + 2]
        if target.month % 100 not in QUARTER_ENDS or not lo <= target.month <= hi:
            continue
        n += 1
        v = risk_reversal(c, p, target, x)
        if v is None:
            skipped += 1
            continue
        yrs = r7.years_between(c.m, p.entry, target.expiry)
        # the quarter's return is booked in its last month, with the two months before it at zero, so that the
        # monthly summaries and tests annualise it correctly
        y, mo = divmod(target.month, 100)
        months += [y * 100 + mo - 2, y * 100 + mo - 1, target.month]
        r += [0.0, 0.0, v]
        mk += [0.0, 0.0, float(c.m.close[target.expiry] / c.m.close[p.entry] - 1.0 - CARRY * yrs)]
    return np.array(months, dtype=np.int64), np.array(r), np.array(mk), skipped, n


def main(stage: str) -> None:
    OUT223.mkdir(parents=True, exist_ok=True)
    c = r7.load_ctx()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID223:
            _, _, _, skipped, n = run(c, g["x"], *FIT223)
            res[f"x{g['x']}"] = {"fit_quarters": n, "priced_share": 1 - skipped / n}
        res["passes_plan_check"] = all(v["priced_share"] >= 0.9 for v in res.values())
        save(OUT223 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT223 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        cc = replace(c, scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID223:
            m, r, mk, skipped, n = run(cc, g["x"], *FIT223)
            xb, beta = excess_over_market(m, r, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / n <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({**g, **s, "beta": beta, "skipped": skipped, "raw_ann_return": float(r.mean() * 12),
                         "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 3), round(float(r.mean() * 12), 4))  # fmt: skip
        if stage == "gross":
            save(OUT223 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT223 / "fit.json", {"grid": rows})
        save(OUT223 / "frozen.json", {"skew_quarterly": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT223 / "frozen.json").read_text())["skew_quarterly"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta, x = float(rule["beta"]), float(rule["x"])
        m, r, mk, _, _ = run(c, x, *TEST223)
        _, r15, _, _, _ = run(replace(c, scale=1.5), x, *TEST223)
        out = {"rule": {"x": x}, "beta": beta, **judge(m, excess_over_market(m, r, mk, beta)[0],
                                                       excess_over_market(m, r15, mk, beta)[0], ALPHA223)}  # fmt: skip
        save(OUT223 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
