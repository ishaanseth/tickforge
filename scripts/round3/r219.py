"""Round 219: the skew premium in Nifty options (docs/round219_plan.md), idea 309.

At the close after each monthly expiry, sell the next monthly Nifty put nearest the index times (1 - x) and buy the
call nearest the index times (1 + x), held to expiry with round 7's prices, costs and settlement; judged beyond the
market with the fit-year beta (after Kozhan, Neuberger and Schneider 2013).

Usage: python r219.py check | fit | gross | test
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

OUT219 = ROOT / "results" / "round219"
N_TESTS219 = 309  # 308 tests to round 218, 1 idea here
ALPHA219 = 0.05 / N_TESTS219
FIT219 = (200901, 202012)
TEST219 = (202101, 202611)
MAX_SKIP = 0.10
GRID219 = [{"x": 0.03}, {"x": 0.05}]


def risk_reversal(c: r7.Ctx, p: r7.Period, x: float) -> float | None:
    """Sell the put near spot*(1-x), buy the call near spot*(1+x); per rupee of notional, after costs."""
    s = r7._setup(c, p)  # noqa: SLF001 - round 7's own helper
    if s is None:
        return None
    ch, spot, settle = s
    put, call = r7.nearest(ch, "PE", spot * (1 - x)), r7.nearest(ch, "CE", spot * (1 + x))
    if put is None or call is None or put.strike >= spot or call.strike <= spot:
        return None
    return r7.legs_pnl([(put, "sell"), (call, "buy")], settle, c.scale) / spot


def run(c: r7.Ctx, x: float, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, int, int]:
    """(expiry months, returns, Nifty futures excess, periods skipped, periods in the window)."""
    months, r, mk, skipped, n = [], [], [], 0, 0
    for p in r7.periods(c.m, "after"):
        if not lo <= p.month <= hi:
            continue
        n += 1
        v = risk_reversal(c, p, x)
        if v is None:
            skipped += 1
            continue
        yrs = r7.years_between(c.m, p.entry, p.expiry)
        months.append(p.month)
        r.append(v)
        mk.append(float(c.m.close[p.expiry] / c.m.close[p.entry] - 1.0 - CARRY * yrs))
    return np.array(months, dtype=np.int64), np.array(r), np.array(mk), skipped, n


def main(stage: str) -> None:
    OUT219.mkdir(parents=True, exist_ok=True)
    c = r7.load_ctx()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID219:
            _, _, _, skipped, n = run(c, g["x"], *FIT219)
            res[f"x{g['x']}"] = {"fit_months": n, "priced_share": 1 - skipped / n}
        res["passes_plan_check"] = all(v["priced_share"] >= 0.9 for v in res.values())
        save(OUT219 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT219 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        cc = replace(c, scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID219:
            m, r, mk, skipped, n = run(cc, g["x"], *FIT219)
            xb, beta = excess_over_market(m, r, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / n <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skipped, "raw_ann_return": float(r.mean() * 12),
                         "qualifies": qual, "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 3), round(float(r.mean() * 12), 4))  # fmt: skip
        if stage == "gross":
            save(OUT219 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT219 / "fit.json", {"grid": rows})
        save(OUT219 / "frozen.json", {"skew": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT219 / "frozen.json").read_text())["skew"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta, x = float(rule["beta"]), float(rule["x"])
        m, r, mk, _, _ = run(c, x, *TEST219)
        _, r15, _, _, _ = run(replace(c, scale=1.5), x, *TEST219)
        out = {"rule": {"x": x}, "beta": beta, **judge(m, excess_over_market(m, r, mk, beta)[0],
                                                       excess_over_market(m, r15, mk, beta)[0], ALPHA219)}  # fmt: skip
        save(OUT219 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
