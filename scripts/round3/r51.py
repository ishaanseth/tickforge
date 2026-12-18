"""Round 51: selling index options on their last day (docs/round51_plan.md), idea 115.

For each weekly Nifty or Bank Nifty expiry, sell the expiring at-the-money call and put at the close of the trading
day before expiry and hold them, unhedged, to expiry. Round 9's data, strikes, contracts and option costs.

Usage: python r51.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r5common import Mkt, to_date
from r7 import Opt, intrinsic, straddle_strike
from r9 import LOT, WEEK_DAYS, Ctx9, combine, futures_month, leg_cost9, listed_near, load9, real_expiries

OUT51 = ROOT / "results" / "round51"
N_TESTS51 = 115  # 114 tests in rounds 1 to 50 and the fund test, 1 idea here
ALPHA51 = 0.05 / N_TESTS51
FIT51 = (0, 20201231)  # expiry dates
TEST51 = (20210101, 20261231)
GRID51 = ("NIFTY", "BANKNIFTY", "both")
MAX_UNPRICED = 0.05  # the data check
MAX_SKIP_FIT = 0.10  # to qualify
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


@dataclass(frozen=True)
class Day51:
    entry: int  # index into the market's dates: the trading day before expiry
    expiry: int
    expiry_date: int
    contract: int = 0  # the expiry as listed on the entry day (0: the same as expiry_date)


def last_days(m: Mkt, book: dict[int, dict[str, list[Opt]]], sym: str) -> list[Day51]:
    """One trade a week: each expiry at most WEEK_DAYS calendar days after the one before, entered the day before."""
    idx = {int(d): i for i, d in enumerate(m.dates)}
    out = []
    for a, b in pairwise(real_expiries(book, sym)):
        if a not in idx or b not in idx or (to_date(b) - to_date(a)).days > WEEK_DAYS:
            continue
        entry = idx[b] - 1
        listed = listed_near(book.get(int(m.dates[entry]), {}).get(sym, []), b)
        out.append(Day51(entry, idx[b], b, listed or 0))
    return out


def sell_last_day(m: Mkt, sym: str, opts: list[Opt] | None, d: Day51, scale: float = 1.0) -> float | None:
    """Profit per rupee of notional from selling the at-the-money straddle for its last day; None if unpriced."""
    if opts is None:
        return None
    spot, settle = float(m.close[d.entry]), float(m.close[d.expiry])
    if not (np.isfinite(spot) and np.isfinite(settle)):
        return None
    want = d.contract or d.expiry_date
    pair = straddle_strike([o for o in opts if o.expiry == want], spot)
    if pair is None:
        return None
    pnl = sum(o.close - intrinsic(o, settle) - leg_cost9(o, "sell", settle, LOT[sym], scale) for o in pair)
    return pnl / spot


def run51(c: Ctx9, sym: str, lo: int, hi: int, scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, int, int]:
    """(expiry months, each month's summed return, weeks priced, weeks unpriced) for expiries from lo to hi."""
    m = c.mkt[sym]
    by_month: dict[int, float] = {}
    priced = skipped = 0
    for d in last_days(m, c.book, sym):
        if not lo <= d.expiry_date <= hi:
            continue
        x = sell_last_day(m, sym, c.book.get(int(m.dates[d.entry]), {}).get(sym), d, scale)
        if x is None:
            skipped += 1
            continue
        priced += 1
        by_month[d.expiry_date // 100] = by_month.get(d.expiry_date // 100, 0.0) + x
    months = np.array(sorted(by_month), dtype=np.int64)
    return months, np.array([by_month[k] for k in months.tolist()]), priced, skipped


def series51(c: Ctx9, point: str, lo: int, hi: int, scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, int, int]:
    if point != "both":
        return run51(c, point, lo, hi, scale)
    runs = [run51(c, s, lo, hi, scale) for s in ("NIFTY", "BANKNIFTY")]
    months, r = combine([(a, b) for a, b, _, _ in runs], 0, 999999)
    return months, r, sum(x[2] for x in runs), sum(x[3] for x in runs)


def check51(c: Ctx9) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for point in GRID51:
        _, _, priced, skipped = series51(c, point, *FIT51)
        share = skipped / max(priced + skipped, 1)
        out[point] = {"weeks": priced + skipped, "unpriced": skipped, "unpriced_share": share,
                      "passes_plan_check": bool(priced > 0 and share <= MAX_UNPRICED)}  # fmt: skip
    return out


def fit51(c: Ctx9, check: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for point in GRID51:
        if not check[point]["passes_plan_check"]:
            continue
        months, r, priced, skipped = series51(c, point, *FIT51)
        s = summarise(months, r)
        share = skipped / max(priced + skipped, 1)
        ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and share <= MAX_SKIP_FIT)
        rows.append({"point": point, **s, "weeks": priced, "unpriced_share": share, "qualifies": ok})
    best = max((x for x in rows if x["qualifies"]), key=lambda x: x["sharpe"], default=None)
    frozen = None if best is None else {k: best[k] for k in ("point", "sharpe", "t_nw", "ann_return")}
    return {"grid": rows, "frozen": frozen}


def passes51(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA51)


def test51(c: Ctx9, point: str) -> dict[str, Any]:
    months, r, priced, skipped = series51(c, point, *TEST51)
    s = summarise(months, r)
    m2, r2, _, _ = series51(c, point, *TEST51, scale=2.0)
    mk = futures_month(c.mkt["NIFTY"], months)
    beta = float(np.cov(r, mk)[0, 1] / np.var(mk, ddof=1))
    checks: dict[str, Any] = {"double_costs": {k: summarise(m2, r2)[k] for k in KEEP}}
    for tag, keep in (("2021_2023", months <= 202312), ("2024_on", months >= 202401)):
        checks[tag] = {k: summarise(months[keep], r[keep])[k] for k in KEEP}
    return {"point": point, **s, "weeks": priced, "unpriced": skipped, "worst_month": float(r.min()),
            "test_beta": beta, "bar": ALPHA51, "passes": passes51(s), "checks": checks,
            "monthly": [[int(a), float(v)] for a, v in zip(months, r, strict=True)]}  # fmt: skip


def main(stage: str) -> None:
    OUT51.mkdir(parents=True, exist_ok=True)
    c = load9()
    if stage == "check":
        out = check51(c)
        save(OUT51 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    check = json.loads((OUT51 / "data_check.json").read_text())
    if stage == "fit":
        res = fit51(c, check)
        save(OUT51 / "fit.json", res)
        save(OUT51 / "frozen.json", {"last_day": res["frozen"]})
        for x in res["grid"]:
            print(x["point"], round(x["ann_return"], 4), round(x["t_nw"], 2), x["years_up"], x["years"],
                  x["weeks"], round(x["unpriced_share"], 3), x["qualifies"])  # fmt: skip
        print("frozen", res["frozen"])
    elif stage == "gross":  # the fit years with no costs, a description only
        rows = []
        for point in GRID51:
            if check[point]["passes_plan_check"]:
                months, r, _, _ = series51(c, point, *FIT51, scale=0.0)
                s = summarise(months, r)
                rows.append({"point": point, "ann_return_before_costs": s["ann_return"], "t_nw": s["t_nw"]})
        save(OUT51 / "gross.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        rule = json.loads((OUT51 / "frozen.json").read_text())["last_day"]
        if rule is None:
            raise SystemExit("nothing frozen")
        res = test51(c, rule["point"])
        save(OUT51 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
