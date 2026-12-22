"""Round 247: selling index straddles across RBI policy days (docs/round247_plan.md), idea 337.

Round 105's delta-hedged at-the-money straddle, sold at the close before each scheduled RBI policy announcement and
bought back at the close of the first trading day on or after it.

Usage: python r247.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, save, summarise
from r5common import side_costs, to_date
from r7 import Opt, b76, implied_vol
from r9 import LEG, LOT, leg_cost9
from r105 import SYMBOLS, DayBook, Night, load105, near_future, qualifies

OUT247 = ROOT / "results" / "round247"
ANN247 = ROOT / "results" / "round34" / "data_check.json"
N_TESTS247 = 337  # 336 tests to round 246, 1 idea here
ALPHA247 = 0.05 / N_TESTS247
FIT247 = (201607, 202012)
TEST247 = (202101, 202611)
MIN_COVER = 0.8
OFF_CYCLE = (20200327, 20200522, 20220504)  # plan amendment 1: meetings called at short notice


def announcements() -> list[int]:
    dates: list[int] = json.loads(ANN247.read_text())["dates"]
    return [d for d in dates if d not in OFF_CYCLE]


def legs_for(days: list[int], ann: int) -> tuple[int, int] | None:
    """(entry day, exit day): the last trading day before the announcement and the first on or after it."""
    before = [d for d in days if d < ann]
    after = [d for d in days if d >= ann]
    if not before or not after:
        return None
    return before[-1], after[0]


def held(sym: str, day: int, today: DayBook, later: DayBook, scale: float = 1.0) -> Night | None:
    """Round 105's straddle sold at one close and bought back at a later close, with the future's delta hedge."""
    opts, futs = today[sym]
    opts2, futs2 = later[sym]
    fe = near_future(futs, day)
    if fe is None or fe not in futs2 or futs2[fe][1] <= 0:
        return None
    f0, f1 = futs[fe][1], futs2[fe][1]
    exps = sorted({e for e, _, _ in opts if e > day})
    if not exps:
        return None
    exp = exps[0]
    strikes = sorted({k for e, k, _ in opts if e == exp})
    k = min(strikes, key=lambda x: (abs(x - f0), x))
    legs = []
    for kind in ("CE", "PE"):
        a, b = opts.get((exp, k, kind)), opts2.get((exp, k, kind))
        if a is None or b is None or a[1] <= 0 or a[2] <= 0 or b[1] <= 0:
            return None
        legs.append((kind, a[1], b[1]))
    sold = sum(c for _, c, _ in legs)
    t = max((to_date(exp) - to_date(day)).days, 1) / 365.0
    sig = implied_vol(sold, f0, k, t)
    delta = 2.0 * b76(f0, k, sig, t)[1] - 1.0
    buy, sell = side_costs(LEG[sym], scale)
    hedge = delta * (f1 - f0) - abs(delta) * (buy * f0 + sell * f1)
    gross = sold - sum(o for _, _, o in legs) + delta * (f1 - f0)
    lot = LOT[sym]
    cost = sum(
        leg_cost9(Opt(exp, k, kind, c), "sell", k, lot, scale) + leg_cost9(Opt(exp, k, kind, o), "buy", k, lot, scale)
        for kind, c, o in legs
    )
    return Night(day, sold - sum(o for _, _, o in legs) - cost + hedge, gross, f0)


def trades(sym: str, days: list[int], book: dict[int, DayBook], scale: float = 1.0) -> list[Night]:
    out = []
    for a in announcements():
        lg = legs_for(days, a)
        if lg is None:
            continue
        n = held(sym, lg[0], book[lg[0]], book[lg[1]], scale)
        if n is not None:
            out.append(n)
    return out


def months_between(lo: int, hi: int) -> list[int]:
    out, y, m = [], lo // 100, lo % 100
    while y * 100 + m <= hi:
        out.append(y * 100 + m)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def monthly(ns: list[Night], lo: int, hi: int, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Every calendar month in the window; months with no announcement count as zero (the plan)."""
    by = dict.fromkeys(months_between(lo, hi), 0.0)
    for n in ns:
        ym = n.day // 100
        if ym in by:
            by[ym] += (n.gross if gross else n.pnl) / n.future
    months = np.array(sorted(by))
    return months, np.array([by[m] for m in months])


def main(stage: str) -> None:
    days, book = load105()
    OUT247.mkdir(parents=True, exist_ok=True)
    fit_ann = [a for a in announcements() if FIT247[0] <= a // 100 <= FIT247[1]]
    if stage == "check":
        res: dict[str, Any] = {"fit_announcements": len(fit_ann)}
        for sym in SYMBOLS:
            ns = [n for n in trades(sym, days, book) if FIT247[0] <= n.day // 100 <= FIT247[1]]
            res[sym] = {"trades": len(ns), "cover": len(ns) / len(fit_ann), "ok": len(ns) / len(fit_ann) >= MIN_COVER}
        save(OUT247 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    check = json.loads((OUT247 / "data_check.json").read_text())
    syms = [s for s in SYMBOLS if check[s]["ok"]]
    if stage in ("fit", "gross"):
        rows = []
        for sym in syms:
            s = summarise(*monthly(trades(sym, days, book), *FIT247, gross=stage == "gross"))
            rows.append({"symbol": sym, **s, "qualifies": qualifies(s)})
            print(stage, sym, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
        if stage == "gross":
            save(OUT247 / "gross.json", [{"symbol": r["symbol"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT247 / "fit.json", {"grid": rows})
        save(OUT247 / "frozen.json", {"straddle": None if best is None else best["symbol"]})
        print("frozen", None if best is None else best["symbol"])
    elif stage == "test":
        sym = json.loads((OUT247 / "frozen.json").read_text())["straddle"]
        if sym is None:
            raise SystemExit("nothing frozen")
        m, x = monthly(trades(sym, days, book), *TEST247)
        _, x15 = monthly(trades(sym, days, book, 1.5), *TEST247)
        v = judge(m, x, x15, ALPHA247)
        save(OUT247 / "test.json", {"symbol": sym, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
