"""Round 114: selling index straddles at the open of expiry day (docs/round114_plan.md), idea 201.

Sell the at-the-money Nifty or Bank Nifty straddle that expires that day at the day's open and let it settle against
the expiring future's close. Reads round 105's cache.

Usage: python r114.py check | fit | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r5common import parse_ohlc
from r7 import Opt
from r9 import LOT, leg_cost9
from r105 import FIT105, SYMBOLS, TEST105, DayBook, load105, qualifies

OUT114 = ROOT / "results" / "round114"
N_TESTS114 = 201  # 200 tests to round 113, 1 idea here
ALPHA114 = 0.05 / N_TESTS114
MIN_COVER = 0.8


@dataclass(frozen=True)
class Trade114:
    day: int
    pnl: float
    gross: float
    future: float


def is_expiry(sym: str, day: int, book: DayBook) -> bool:
    return any(e == day for e, _, _ in book[sym][0])


INDEX_FILES = {"NIFTY": "nifty", "BANKNIFTY": "bank"}


def index_closes() -> dict[str, dict[int, float]]:
    """Round 5's Yahoo index closes, the price index options settle against on their expiry day."""
    out = {}
    for sym, name in INDEX_FILES.items():
        d, _, cl = parse_ohlc(json.loads((ROOT / "data" / "india" / f"{name}.json").read_text()))
        out[sym] = {int(a): float(b) for a, b in zip(d, cl, strict=True)}
    return out


def expiry_trade(
    sym: str, day: int, book: DayBook, scale: float = 1.0, settle_at: float | None = None
) -> Trade114 | None:
    opts, futs = book[sym]
    fe = day if day in futs else min((e for e in futs if e > day), default=None)
    if fe is None:
        return None
    f_open, f_close = futs[fe]
    if f_open <= 0 or f_close <= 0:
        return None
    strikes = sorted({k for e, k, _ in opts if e == day})
    if not strikes:
        return None
    k = min(strikes, key=lambda x: (abs(x - f_open), x))
    ce, pe = opts.get((day, k, "CE")), opts.get((day, k, "PE"))
    if ce is None or pe is None or ce[0] <= 0 or pe[0] <= 0:
        return None
    # Options settle against the index's close. A weekly expiry that is not a month's end has no future expiring that
    # day, and the next future's close carries its premium over the index, so the index close is used when given.
    settle = settle_at if settle_at is not None else f_close
    gross = ce[0] + pe[0] - max(settle - k, 0.0) - max(k - settle, 0.0)
    cost = sum(
        leg_cost9(Opt(day, k, kind, p), "sell", settle, LOT[sym], scale) for kind, p in (("CE", ce[0]), ("PE", pe[0]))
    )
    return Trade114(day, gross - cost, gross, f_open)


def trades(
    sym: str,
    days: list[int],
    book: dict[int, DayBook],
    scale: float = 1.0,
    idx: dict[str, dict[int, float]] | None = None,
) -> tuple[list[Trade114], int]:
    idx = idx if idx is not None else index_closes()
    out, n = [], 0
    for d in days:
        if is_expiry(sym, d, book[d]):
            n += 1
            s = idx[sym].get(d)
            if s is None:
                continue
            t = expiry_trade(sym, d, book[d], scale, s)
            if t is not None:
                out.append(t)
    return out, n


def monthly(ts: list[Trade114], lo: int, hi: int, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    by: dict[int, float] = {}
    for t in ts:
        ym = t.day // 100
        if lo <= ym <= hi:
            by[ym] = by.get(ym, 0.0) + (t.gross if gross else t.pnl) / t.future
    months = np.array(sorted(by))
    return months, np.array([by[m] for m in months])


def main(stage: str) -> None:
    days, book = load105()
    OUT114.mkdir(parents=True, exist_ok=True)
    fit_days = [d for d in days if FIT105[0] <= d // 100 <= FIT105[1]]
    if stage == "check":
        res = {}
        for sym in SYMBOLS:
            ts, n = trades(sym, fit_days, book)
            res[sym] = {"expiry_days": n, "trades": len(ts), "cover": len(ts) / max(n, 1)}
            res[sym]["ok"] = res[sym]["cover"] >= MIN_COVER
        save(OUT114 / "data_check.json", res)
        print(json.dumps(res))
    elif stage == "fit":
        check = json.loads((OUT114 / "data_check.json").read_text())
        grid, gross = [], []
        for sym in SYMBOLS:
            if not check[sym]["ok"]:
                continue
            ts, _ = trades(sym, days, book)
            s = summarise(*monthly(ts, *FIT105))
            grid.append({"symbol": sym, **{k: v for k, v in s.items() if k != "monthly"}, "qualifies": qualifies(s)})
            g = summarise(*monthly(ts, *FIT105, gross=True))
            gross.append({"symbol": sym, **{k: v for k, v in g.items() if k != "monthly"}})
        save(OUT114 / "fit.json", {"grid": grid})
        save(OUT114 / "gross.json", {"grid": gross})
        ok = [g for g in grid if g["qualifies"]]
        frozen = max(ok, key=lambda g: g["sharpe"])["symbol"] if ok else None
        save(OUT114 / "frozen.json", {"expiry": frozen})
        print(json.dumps({"fit": grid, "gross": gross, "frozen": frozen})[:4000])
    elif stage == "test":
        sym = json.loads((OUT114 / "frozen.json").read_text())["expiry"]
        if not sym:
            print("nothing frozen")
            return
        ts, _ = trades(sym, days, book)
        s = summarise(*monthly(ts, *TEST105))
        s2 = summarise(*monthly(trades(sym, days, book, 2.0)[0], *TEST105))
        out: dict[str, Any] = {"symbol": sym, **s, "bar": ALPHA114,
               "passes": bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA114),
               "twice_costs": {k: s2[k] for k in ("ann_return", "t_nw", "p_one_sided")},
               "2021_2023": summarise(*monthly(ts, 202101, 202312))["ann_return"],
               "2024_on": summarise(*monthly(ts, 202401, 202612))["ann_return"]}  # fmt: skip
        save(OUT114 / "test.json", out)
        print(json.dumps({k: v for k, v in out.items() if k != "monthly"}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
