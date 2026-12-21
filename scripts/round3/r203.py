"""Round 203: the quarter's losers among all liquid NSE shares, next quarter's first week (docs/round203_plan.md),
idea 293.

At each quarter's last share-file day, buy the N liquid NSE shares (at least Rs 50 lakh a day) with the lowest
quarter return at the first later close not locked at the upper limit, hold 5 file days, and sell at the first close
not locked at the lower limit, against a Nifty futures short; round 186's equal-weighted book.

Usage: python r203.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from itertools import pairwise
from typing import Any

import lim185
import numpy as np
import r138
from pit import judge
from r3common import ROOT, excess_over_market, qualifies, save, summarise
from r5common import align, build, market
from r186 import BUY_WITHIN, SELL_WITHIN, book, liquid

OUT203 = ROOT / "results" / "round203"
N_TESTS203 = 293  # 292 tests to round 202, 1 idea here
ALPHA203 = 0.05 / N_TESTS203
FIT203 = (201001, 202012)
TEST203 = (202101, 202611)
GRID203: list[dict[str, Any]] = [{"n": 20}, {"n": 40}]
HOLD, MIN_DAYS, MIN_ELIGIBLE = 5, 50, 200


def quarter_ends(days: np.ndarray) -> list[int]:
    """Indices of the last file day of each March, June, September and December."""
    mo = days // 100
    last = np.flatnonzero(np.r_[mo[1:] != mo[:-1], True])
    return [int(i) for i in last if int(mo[i]) % 100 in (3, 6, 9, 12)]


def scores(d: dict[str, np.ndarray], prev: int, t: int) -> dict[int, float]:
    """Share index -> compounded return over file days prev+1..t, for liquid shares with at least MIN_DAYS returns."""
    r = d["ret"][prev + 1 : t + 1]
    ok = np.isfinite(r)
    cnt = ok.sum(axis=0)
    comp = np.prod(np.where(ok, 1.0 + r.astype(np.float64), 1.0), axis=0) - 1.0
    out = {}
    for j in np.flatnonzero(cnt >= MIN_DAYS).tolist():
        if liquid(d["value"], t, j):
            out[j] = float(comp[j])
    return out


def trades(d: dict[str, np.ndarray], n: int) -> tuple[list[tuple[int, int, int]], dict[int, int]]:
    """(share, purchase day, sale day) for every quarter turn, and the number eligible at each quarter end."""
    ret, up, down = d["ret"], d["up"], d["down"]
    days = d["days"]
    out, counts = [], {}
    for prev, t in pairwise(quarter_ends(days)):
        sc = scores(d, prev, t)
        counts[int(days[t])] = len(sc)
        if len(sc) < 2 * n:
            continue
        for j in sorted(sc, key=lambda k: (sc[k], k))[:n]:
            entry = next((e for e in range(t + 1, min(len(days), t + 1 + BUY_WITHIN))
                          if np.isfinite(ret[e, j]) and not up[e, j]), None)  # fmt: skip
            if entry is None or entry + HOLD >= len(days):
                continue
            last = min(len(days) - 1, entry + HOLD + SELL_WITHIN)
            stop = next((k for k in range(entry + HOLD, last + 1) if np.isfinite(ret[k, j]) and not down[k, j]), last)
            out.append((j, entry, stop))
    return out, counts


def series(d: dict[str, np.ndarray], tr: list[tuple[int, int, int]], lo: int, hi: int, scale: float,
           beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float]:  # fmt: skip
    m = build("nifty")
    days = d["days"]
    hedge = align(days, m.dates, m.rc)
    mk = align(days, m.dates, market(m))
    expiry = np.flatnonzero(np.isin(days, m.dates[m.expiry]))
    r = book(d, tr, hedge, expiry, scale)
    ms, x = r138.monthly(days, r, lo, hi)
    _, xm = r138.monthly(days, np.where(np.isfinite(r), mk, np.nan), lo, hi)
    xb, b = excess_over_market(ms, x, xm, beta)
    return ms, xb, b


def main(stage: str) -> None:
    OUT203.mkdir(parents=True, exist_ok=True)
    d = lim185.load()
    if stage == "check":
        _, counts = trades(d, 20)
        fit = {k: v for k, v in counts.items() if FIT203[0] <= k // 100 <= FIT203[1]}
        res = {
            "fit_quarters": len(fit),
            "min_eligible": min(fit.values()),
            "median_eligible": float(np.median(list(fit.values()))),
            "passes_plan_check": bool(len(fit) == 44 and min(fit.values()) >= MIN_ELIGIBLE),
        }
        save(OUT203 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT203 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID203:
            tr, _ = trades(d, g["n"])
            ms, xb, beta = series(d, tr, *FIT203, scale)
            s = summarise(ms, xb)
            rows.append({**g, **s, "beta": beta, "trades": len(tr), "qualifies": qualifies(s),
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, len(tr), round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  round(beta, 3))  # fmt: skip
        if stage == "gross":
            save(OUT203 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT203 / "fit.json", {"grid": rows})
        save(OUT203 / "frozen.json", {"quarter_losers_wide": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT203 / "frozen.json").read_text())["quarter_losers_wide"]
        if rule is None:
            raise SystemExit("nothing frozen")
        tr, _ = trades(d, int(rule["n"]))
        beta = float(rule["beta"])
        xs = {sc: series(d, tr, *TEST203, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"n": rule["n"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA203),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT203 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
