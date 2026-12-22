"""Round 249: selling index straddles across US Federal Reserve announcements (docs/round249_plan.md), idea 339.

Round 247's straddle, sold at the close of the last Indian trading day on or before each scheduled FOMC announcement
(the statement comes after the Indian close) and bought back at the close of the next Indian trading day.

Usage: python r249.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, save, summarise
from r5common import side_costs, to_date
from r7 import Opt, b76, implied_vol
from r9 import LEG, LOT, leg_cost9
import r33
from r105 import SYMBOLS, DayBook, Night, load105, near_future, qualifies

OUT249 = ROOT / "results" / "round249"
N_TESTS249 = 339  # 338 tests to round 248, 1 idea here
ALPHA249 = 0.05 / N_TESTS249
FIT249 = (201607, 202012)
TEST249 = (202101, 202611)
MIN_COVER = 0.8


def download() -> None:
    import urllib.request

    r33.DATA33.mkdir(parents=True, exist_ok=True)
    for name in r33.pages():
        req = urllib.request.Request(r33.URL33.format(name=name), headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            (r33.DATA33 / name).write_bytes(resp.read())
        time.sleep(0.3)
    md5 = {n: hashlib.md5((r33.DATA33 / n).read_bytes()).hexdigest() for n in r33.pages()}  # noqa: S324
    save(OUT249 / "source_md5.json", md5)


def announcements() -> list[int]:
    return r33.announcements()


def legs_for(days: list[int], ann: int) -> tuple[int, int] | None:
    """(entry day, exit day): the last Indian trading day on or before the US announcement date and the next one."""
    before = [d for d in days if d <= ann]
    after = [d for d in days if d > ann]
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
    OUT249.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        return
    days, book = load105()
    fit_ann = [a for a in announcements() if FIT249[0] <= a // 100 <= FIT249[1]]
    if stage == "check":
        res: dict[str, Any] = {"fit_announcements": len(fit_ann)}
        for sym in SYMBOLS:
            ns = [n for n in trades(sym, days, book) if FIT249[0] <= n.day // 100 <= FIT249[1]]
            res[sym] = {"trades": len(ns), "cover": len(ns) / len(fit_ann), "ok": len(ns) / len(fit_ann) >= MIN_COVER}
        save(OUT249 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    check = json.loads((OUT249 / "data_check.json").read_text())
    syms = [s for s in SYMBOLS if check[s]["ok"]]
    if stage in ("fit", "gross"):
        rows = []
        for sym in syms:
            s = summarise(*monthly(trades(sym, days, book), *FIT249, gross=stage == "gross"))
            rows.append({"symbol": sym, **s, "qualifies": qualifies(s)})
            print(stage, sym, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
        if stage == "gross":
            save(OUT249 / "gross.json", [{"symbol": r["symbol"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT249 / "fit.json", {"grid": rows})
        save(OUT249 / "frozen.json", {"straddle": None if best is None else best["symbol"]})
        print("frozen", None if best is None else best["symbol"])
    elif stage == "test":
        sym = json.loads((OUT249 / "frozen.json").read_text())["straddle"]
        if sym is None:
            raise SystemExit("nothing frozen")
        m, x = monthly(trades(sym, days, book), *TEST249)
        _, x15 = monthly(trades(sym, days, book, 1.5), *TEST249)
        v = judge(m, x, x15, ALPHA249)
        save(OUT249 / "test.json", {"symbol": sym, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
