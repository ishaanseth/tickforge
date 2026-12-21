"""Round 220: selling the front of the Nifty volatility curve (docs/round220_plan.md), idea 310.

At the close after each monthly expiry, sell the next monthly at-the-money Nifty straddle and buy the same strike's
straddle on the following expiry (one or half a straddle); the short leg settles at expiry, the long leg is sold at
the close after that expiry. Round 7's prices and costs; judged beyond the market with the fit-year beta.

Usage: python r220.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from itertools import pairwise
from typing import Any

import numpy as np
import r7
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import CARRY

OUT220 = ROOT / "results" / "round220"
N_TESTS220 = 310  # 309 tests to round 219, 1 idea here
ALPHA220 = 0.05 / N_TESTS220
FIT220 = (200901, 202012)
TEST220 = (202101, 202611)
MAX_SKIP = 0.10
GRID220 = [{"long": 1.0}, {"long": 0.5}]


def fees(p: float, scale: float) -> float:
    """Round 7's charges on one leg other than STT and stamp duty, in index points."""
    return scale * ((r7.NSE_OPT * p + r7.SEBI * p + r7.BROKER_PT) * (1 + r7.GST) + max(r7.SLIP_PCT * p, r7.SLIP_MIN))


def calendar(c: r7.Ctx, p: r7.Period, nxt: r7.Period, long: float) -> float | None:
    """Short the front straddle to expiry, long `long` straddles of the next expiry to the close after; per rupee."""
    s = r7._setup(c, p)
    if s is None:
        return None
    front, spot, settle = s
    pair = r7.straddle_strike(front, spot)
    if pair is None:
        return None
    k = pair[0].strike
    opts = c.book.get(int(c.m.dates[p.entry]))
    later = c.book.get(int(c.m.dates[nxt.entry]))
    if opts is None or later is None:
        return None
    back = {o.kind: o for o in r7.chain(opts, nxt.month) if o.strike == k}
    if set(back) != {"CE", "PE"}:
        return None
    exp = back["CE"].expiry
    after = {o.kind: o for o in later if o.expiry == exp and o.strike == k}
    if set(after) != {"CE", "PE"}:
        return None
    short = r7.legs_pnl([(pair[0], "sell"), (pair[1], "sell")], settle, c.scale)
    lng = 0.0
    for kind in ("CE", "PE"):
        p0, p1 = back[kind].close, after[kind].close
        cost = c.scale * (r7.STAMP_OPT * p0 + r7.STT_OPT * p1) + fees(p0, c.scale) + fees(p1, c.scale)
        lng += p1 - p0 - cost
    return (short + long * lng) / spot


def run(c: r7.Ctx, long: float, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, int, int]:
    """(expiry months, returns, Nifty futures excess from entry to the next entry, periods skipped, periods)."""
    months, r, mk, skipped, n = [], [], [], 0, 0
    ps = r7.periods(c.m, "after")
    for p, nxt in pairwise(ps):
        if not lo <= p.month <= hi:
            continue
        n += 1
        v = calendar(c, p, nxt, long)
        if v is None:
            skipped += 1
            continue
        yrs = r7.years_between(c.m, p.entry, nxt.entry)
        months.append(p.month)
        r.append(v)
        mk.append(float(c.m.close[nxt.entry] / c.m.close[p.entry] - 1.0 - CARRY * yrs))
    return np.array(months, dtype=np.int64), np.array(r), np.array(mk), skipped, n


def main(stage: str) -> None:
    OUT220.mkdir(parents=True, exist_ok=True)
    c = r7.load_ctx()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID220:
            _, _, _, skipped, n = run(c, g["long"], *FIT220)
            res[f"long{g['long']}"] = {"fit_months": n, "priced_share": 1 - skipped / n}
        res["passes_plan_check"] = all(v["priced_share"] >= 0.9 for v in res.values())
        save(OUT220 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT220 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        cc = replace(c, scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID220:
            m, r, mk, skipped, n = run(cc, g["long"], *FIT220)
            xb, beta = excess_over_market(m, r, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / n <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({**g, **s, "beta": beta, "skipped": skipped, "raw_ann_return": float(r.mean() * 12),
                         "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 3), round(float(r.mean() * 12), 4))  # fmt: skip
        if stage == "gross":
            save(OUT220 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT220 / "fit.json", {"grid": rows})
        save(OUT220 / "frozen.json", {"calendar": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT220 / "frozen.json").read_text())["calendar"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta, x = float(rule["beta"]), float(rule["long"])
        m, r, mk, _, _ = run(c, x, *TEST220)
        _, r15, _, _, _ = run(replace(c, scale=1.5), x, *TEST220)
        out = {"rule": {"long": x}, "beta": beta, **judge(m, excess_over_market(m, r, mk, beta)[0],
                                                       excess_over_market(m, r15, mk, beta)[0], ALPHA220)}  # fmt: skip
        save(OUT220 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
