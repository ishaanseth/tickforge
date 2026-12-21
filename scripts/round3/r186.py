"""Round 186: round 185's locked upper closes with a 5-purchase data check (docs/round186_plan.md), idea 276.

The rule is round 185's: buy a liquid NSE share at the first close after a locked upper-limit close that is not
itself locked, hedged with a Nifty futures short, hold H file days, and sell at the first close not locked at the
lower limit.

Usage: python r186.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import lim185
import numpy as np
import r138
from pit import judge
from r3common import ROOT, excess_over_market, qualifies, save, summarise
from r5common import align, build, market, side_costs
from r8 import stock_costs

OUT186 = ROOT / "results" / "round186"
N_TESTS186 = 276  # 275 tests to round 185, 1 idea here
ALPHA186 = 0.05 / N_TESTS186
FIT186 = (201001, 202012)
TEST186 = (202101, 202611)
GRID186: list[dict[str, Any]] = [{"hold": 5}, {"hold": 20}]
LOOK, MIN_TRADED, MIN_VALUE = 60, 40, 5e6
BUY_WITHIN, SELL_WITHIN = 5, 10
MIN_PURCHASES = 5


def liquid(value: np.ndarray, t: int, j: int) -> bool:
    """Median rupees traded over the LOOK file days before t is at least MIN_VALUE, with MIN_TRADED days traded."""
    v = value[max(0, t - LOOK) : t, j]
    v = v[v > 0]
    return bool(len(v) >= MIN_TRADED and float(np.median(v)) >= MIN_VALUE)


def trades(d: dict[str, np.ndarray], hold: int) -> list[tuple[int, int, int]]:
    """(share, purchase day, sale day) indices, one open position per share at a time."""
    ret, up, down, value = d["ret"], d["up"], d["down"], d["value"]
    n = len(d["days"])
    busy_until: dict[int, int] = {}
    out = []
    ts, js = np.nonzero(up)
    for t, j in sorted(zip(ts.tolist(), js.tolist(), strict=True)):
        if busy_until.get(j, -1) >= t or not liquid(value, t, j):
            continue
        entry = next((e for e in range(t + 1, min(n, t + 1 + BUY_WITHIN)) if np.isfinite(ret[e, j]) and not up[e, j]),
                     None)  # fmt: skip
        if entry is None or entry + hold >= n:
            continue
        last = min(n - 1, entry + hold + SELL_WITHIN)
        stop = next((k for k in range(entry + hold, last + 1) if np.isfinite(ret[k, j]) and not down[k, j]), last)
        out.append((j, entry, stop))
        busy_until[j] = stop
    return out


def book(d: dict[str, np.ndarray], tr: list[tuple[int, int, int]], hedge: np.ndarray, expiry: np.ndarray,
         scale: float) -> np.ndarray:  # fmt: skip
    """Daily return of the equal-weighted open positions, zero on days with none."""
    n = len(d["days"])
    buy, sell = stock_costs(scale)
    fbuy, fsell = side_costs("nifty", scale)
    gain, cost, count = np.zeros(n), np.zeros(n), np.zeros(n)
    exp = np.zeros(n, bool)
    exp[expiry] = True
    h = np.nan_to_num(hedge)
    for j, e, s in tr:
        r = np.nan_to_num(d["ret"][e + 1 : s + 1, j].astype(np.float64))
        gain[e + 1 : s + 1] += r - h[e + 1 : s + 1]
        count[e + 1 : s + 1] += 1
        cost[e + 1] += buy + fsell
        cost[s] += sell + fbuy
        cost[e + 1 : s] += exp[e + 1 : s] * (fbuy + fsell)
    out = np.where(count > 0, (gain - cost) / np.maximum(count, 1), 0.0)
    first = min((e for _, e, _ in tr), default=n)
    out[: first + 1] = np.nan
    return out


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
    OUT186.mkdir(parents=True, exist_ok=True)
    d = lim185.load()
    days = d["days"]
    if stage == "check":
        tr = trades(d, 5)
        mo = days // 100
        fit_months = [int(q) for q in np.unique(mo) if FIT186[0] <= q <= FIT186[1]]
        per = {q: 0 for q in fit_months}
        for _, e, _ in tr:
            q = int(mo[e])
            if q in per:
                per[q] += 1
        share = sum(1 for v in per.values() if v >= MIN_PURCHASES) / len(per)
        res = {"fit_months": len(per), "median_purchases": float(np.median(list(per.values()))),
               "min_purchases": min(per.values()), "share_5_or_more": share,
               "passes_plan_check": bool(share >= 0.9)}  # fmt: skip
        save(OUT186 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT186 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID186:
            tr = trades(d, g["hold"])
            ms, xb, beta = series(d, tr, *FIT186, scale)
            s = summarise(ms, xb)
            rows.append({**g, **s, "beta": beta, "trades": len(tr), "qualifies": qualifies(s),
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, len(tr), round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  round(beta, 3))  # fmt: skip
        if stage == "gross":
            save(OUT186 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT186 / "fit.json", {"grid": rows})
        save(OUT186 / "frozen.json", {"limit_up": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT186 / "frozen.json").read_text())["limit_up"]
        if rule is None:
            raise SystemExit("nothing frozen")
        tr = trades(d, int(rule["hold"]))
        beta = float(rule["beta"])
        xs = {sc: series(d, tr, *TEST186, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"hold": rule["hold"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA186),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT186 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
