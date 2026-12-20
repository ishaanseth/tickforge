"""Round 119: short index strangles in the last three days (docs/round119_plan.md), idea 206.

Sell the Nifty or Bank Nifty call and put about w away from the future at the close three trading days before expiry
and let them settle against the index's close on expiry day. Reads round 105's cache and round 5's index closes.

Usage: python r119.py check | fit | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r7 import Opt
from r9 import LOT, leg_cost9
from r105 import FIT105, SYMBOLS, TEST105, DayBook, load105, qualifies
from r114 import index_closes, is_expiry

OUT119 = ROOT / "results" / "round119"
N_TESTS119 = 206  # 205 tests to round 118, 1 idea here
ALPHA119 = 0.05 / N_TESTS119
LEAD = 3
WIDTHS = (0.02, 0.03)
MIN_COVER = 0.8
GRID = [(s, w) for s in SYMBOLS for w in WIDTHS]


@dataclass(frozen=True)
class Trade119:
    expiry: int
    pnl: float
    gross: float
    future: float


def strangle_trade(
    sym: str, expiry: int, entry: DayBook, settle: float, w: float, scale: float = 1.0
) -> Trade119 | None:
    opts, futs = entry[sym]
    fe = min((e for e in futs if e >= expiry), default=None)
    if fe is None:
        return None
    f = futs[fe][1]
    calls = [k for (e, k, t), v in opts.items() if e == expiry and t == "CE" and k > f and v[1] > 0 and v[2] > 0]
    puts = [k for (e, k, t), v in opts.items() if e == expiry and t == "PE" and k < f and v[1] > 0 and v[2] > 0]
    if not calls or not puts:
        return None
    kc = min(calls, key=lambda k: (abs(k - (1 + w) * f), k))
    kp = min(puts, key=lambda k: (abs(k - (1 - w) * f), -k))
    pc, pp = opts[(expiry, kc, "CE")][1], opts[(expiry, kp, "PE")][1]
    gross = pc + pp - max(settle - kc, 0.0) - max(kp - settle, 0.0)
    lot = LOT[sym]
    cost = leg_cost9(Opt(expiry, kc, "CE", pc), "sell", settle, lot, scale)
    cost += leg_cost9(Opt(expiry, kp, "PE", pp), "sell", settle, lot, scale)
    return Trade119(expiry, gross - cost, gross, f)


def trades(sym: str, w: float, days: list[int], book: dict[int, DayBook], idx: dict[str, dict[int, float]],
           scale: float = 1.0) -> tuple[list[Trade119], int]:  # fmt: skip
    out, n = [], 0
    for i, d in enumerate(days):
        if i < LEAD or not is_expiry(sym, d, book[d]) or d not in idx[sym]:
            continue
        n += 1
        t = strangle_trade(sym, d, book[days[i - LEAD]], idx[sym][d], w, scale)
        if t is not None:
            out.append(t)
    return out, n


def monthly(ts: list[Trade119], lo: int, hi: int, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    by: dict[int, float] = {}
    for t in ts:
        ym = t.expiry // 100
        if lo <= ym <= hi:
            by[ym] = by.get(ym, 0.0) + (t.gross if gross else t.pnl) / t.future
    months = np.array(sorted(by))
    return months, np.array([by[m] for m in months])


def main(stage: str) -> None:
    days, book = load105()
    idx = index_closes()
    OUT119.mkdir(parents=True, exist_ok=True)
    fit_days = [d for d in days if FIT105[0] <= d // 100 <= FIT105[1]]
    if stage == "check":
        res = {}
        for sym, w in GRID:
            ts, _ = trades(sym, w, days, book, idx)
            nf = sum(1 for d in fit_days if is_expiry(sym, d, book[d]))
            got = sum(1 for t in ts if FIT105[0] <= t.expiry // 100 <= FIT105[1])
            res[f"{sym}_{w}"] = {"fit_expiries": nf, "trades": got, "cover": got / max(nf, 1),
                                 "ok": got / max(nf, 1) >= MIN_COVER}  # fmt: skip
        save(OUT119 / "data_check.json", res)
        print(json.dumps(res))
    elif stage == "fit":
        check = json.loads((OUT119 / "data_check.json").read_text())
        grid, gross = [], []
        for sym, w in GRID:
            if not check[f"{sym}_{w}"]["ok"]:
                continue
            ts, _ = trades(sym, w, days, book, idx)
            s = summarise(*monthly(ts, *FIT105))
            grid.append({"symbol": sym, "w": w, **{k: v for k, v in s.items() if k != "monthly"},
                         "qualifies": qualifies(s)})  # fmt: skip
            g = summarise(*monthly(ts, *FIT105, gross=True))
            gross.append({"symbol": sym, "w": w, **{k: v for k, v in g.items() if k != "monthly"}})
        save(OUT119 / "fit.json", {"grid": grid})
        save(OUT119 / "gross.json", {"grid": gross})
        ok = [g for g in grid if g["qualifies"]]
        best = max(ok, key=lambda g: g["sharpe"]) if ok else None
        save(OUT119 / "frozen.json", {"strangle": None if best is None else {"symbol": best["symbol"], "w": best["w"]}})
        print(json.dumps({"fit": grid, "gross": gross})[:5000])
    elif stage == "test":
        rule = json.loads((OUT119 / "frozen.json").read_text())["strangle"]
        if not rule:
            print("nothing frozen")
            return
        sym, w = rule["symbol"], rule["w"]
        ts, _ = trades(sym, w, days, book, idx)
        s = summarise(*monthly(ts, *TEST105))
        s2 = summarise(*monthly(trades(sym, w, days, book, idx, 2.0)[0], *TEST105))
        out: dict[str, Any] = {"rule": rule, **s, "bar": ALPHA119,
               "passes": bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA119),
               "twice_costs": {k: s2[k] for k in ("ann_return", "t_nw", "p_one_sided")},
               "2021_2023": summarise(*monthly(ts, 202101, 202312))["ann_return"],
               "2024_on": summarise(*monthly(ts, 202401, 202612))["ann_return"]}  # fmt: skip
        save(OUT119 / "test.json", out)
        print(json.dumps({k: v for k, v in out.items() if k != "monthly"}))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
