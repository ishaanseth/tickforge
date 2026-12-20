"""Round 105: selling index straddles overnight (docs/round105_plan.md), idea 192.

Sell the nearest-expiry at-the-money Nifty or Bank Nifty straddle at the close, delta-hedged with the near-month
future, and buy both back at the next day's open. Reads the F&O day files on disk and downloads nothing.

Usage: python r105.py check | fit | test
"""

from __future__ import annotations

import csv
import io
import json
import pickle
import sys
import zipfile
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r5common import side_costs, to_date
from r7 import Opt, _date, b76, implied_vol
from r9 import LEG, LOT, leg_cost9

OUT105 = ROOT / "results" / "round105"
DATA105 = ROOT / "data" / "nsefo"
CACHE105 = DATA105 / "night105.pkl"
N_TESTS105 = 192  # 191 tests to round 104, 1 idea here
ALPHA105 = 0.05 / N_TESTS105
SYMBOLS = ("NIFTY", "BANKNIFTY")
FIT105 = (201607, 202012)
TEST105 = (202101, 202612)
MIN_COVER = 0.8

# per symbol: options {(expiry, strike, kind): (open, close, contracts)}, futures {expiry: (open, close)}
DayBook = dict[str, tuple[dict[tuple[int, float, str], tuple[float, float, float]], dict[int, tuple[float, float]]]]


def parse105(text: str) -> DayBook:
    rows = list(csv.DictReader(io.StringIO(text)))
    out: DayBook = {s: ({}, {}) for s in SYMBOLS}
    if not rows:
        return out
    keys = {k.strip() for k in rows[0] if k is not None}
    if "INSTRUMENT" in keys:
        f = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
             "op": "OPEN", "cl": "CLOSE", "n": "CONTRACTS", "opt": "OPTIDX", "fut": "FUTIDX"}  # fmt: skip
    elif "FinInstrmTp" in keys:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
             "op": "OpnPric", "cl": "ClsPric", "n": "TtlTradgVol", "opt": "IDO", "fut": "IDF"}  # fmt: skip
    else:
        raise ValueError("unknown bhavcopy format")
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        sym, inst = g[f["sym"]], g[f["inst"]]
        if sym not in out or inst not in (f["opt"], f["fut"]):
            continue
        try:
            op, cl, n = float(g[f["op"]] or 0), float(g[f["cl"]] or 0), float(g[f["n"]] or 0)
        except ValueError:
            continue
        exp = _date(g[f["exp"]])
        if inst == f["fut"]:
            if cl > 0:
                out[sym][1][exp] = (op, cl)
        elif g[f["typ"]] in ("CE", "PE"):
            out[sym][0][(exp, float(g[f["k"]]), g[f["typ"]])] = (op, cl, n)
    return out


def load105() -> tuple[list[int], dict[int, DayBook]]:
    if CACHE105.exists():
        with CACHE105.open("rb") as fh:
            days, book = pickle.load(fh)  # noqa: S301 - our own cache
        return days, book
    book = {}
    for path in sorted(DATA105.glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            book[int(path.stem)] = parse105(z.read(name).decode("utf-8", "replace"))
    days = sorted(book)
    with CACHE105.open("wb") as fh:
        pickle.dump((days, book), fh)
    return days, book


@dataclass(frozen=True)
class Night:
    day: int
    pnl: float  # index points after costs
    gross: float  # index points before costs
    future: float  # the future's close on day t


def near_future(futs: dict[int, tuple[float, float]], day: int) -> int | None:
    later = [e for e in futs if e > day]
    return min(later) if later else None


def night(sym: str, day: int, today: DayBook, nxt: DayBook, scale: float = 1.0) -> Night | None:
    opts, futs = today[sym]
    opts2, futs2 = nxt[sym]
    fe = near_future(futs, day)
    if fe is None or fe not in futs2 or futs2[fe][0] <= 0:
        return None
    f0, f1 = futs[fe][1], futs2[fe][0]
    exps = sorted({e for e, _, _ in opts if e > day})
    if not exps:
        return None
    exp = exps[0]
    strikes = sorted({k for e, k, _ in opts if e == exp})
    k = min(strikes, key=lambda x: (abs(x - f0), x))
    legs = []
    for kind in ("CE", "PE"):
        a, b = opts.get((exp, k, kind)), opts2.get((exp, k, kind))
        if a is None or b is None or a[1] <= 0 or a[2] <= 0 or b[0] <= 0:
            return None
        legs.append((kind, a[1], b[0]))
    sold = sum(c for _, c, _ in legs)
    t = max((to_date(exp) - to_date(day)).days, 1) / 365.0
    sig = implied_vol(sold, f0, k, t)
    delta = 2.0 * b76(f0, k, sig, t)[1] - 1.0  # long straddle's delta; the short straddle is hedged by buying it
    buy, sell = side_costs(LEG[sym], scale)
    hedge = delta * (f1 - f0) - abs(delta) * (buy * f0 + sell * f1)
    gross = sold - sum(o for _, _, o in legs) + delta * (f1 - f0)
    lot = LOT[sym]
    cost = sum(
        leg_cost9(Opt(exp, k, kind, c), "sell", k, lot, scale) + leg_cost9(Opt(exp, k, kind, o), "buy", k, lot, scale)
        for kind, c, o in legs
    )
    pnl = sold - sum(o for _, _, o in legs) - cost + hedge
    return Night(day, pnl, gross, f0)


def nights(sym: str, days: list[int], book: dict[int, DayBook], scale: float = 1.0) -> list[Night]:
    out = []
    for d0, d1 in pairwise(days):
        n = night(sym, d0, book[d0], book[d1], scale)
        if n is not None:
            out.append(n)
    return out


def monthly(ns: list[Night], lo: int, hi: int, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    by: dict[int, float] = {}
    for n in ns:
        ym = n.day // 100
        if lo <= ym <= hi:
            by[ym] = by.get(ym, 0.0) + (n.gross if gross else n.pnl) / n.future
    months = np.array(sorted(by))
    return months, np.array([by[m] for m in months])


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])


def main(stage: str) -> None:
    days, book = load105()
    fit_days = [d for d in days if FIT105[0] <= d // 100 <= FIT105[1]]
    OUT105.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = {}
        for sym in SYMBOLS:
            ns = [n for n in nights(sym, days, book) if FIT105[0] <= n.day // 100 <= FIT105[1]]
            res[sym] = {"fit_days": len(fit_days), "nights": len(ns), "cover": len(ns) / len(fit_days)}
            res[sym]["ok"] = res[sym]["cover"] >= MIN_COVER
        save(OUT105 / "data_check.json", res)
        print(json.dumps(res))
    elif stage == "fit":
        check = json.loads((OUT105 / "data_check.json").read_text())
        grid, gross = [], []
        for sym in SYMBOLS:
            if not check[sym]["ok"]:
                continue
            ns = nights(sym, days, book)
            s = summarise(*monthly(ns, *FIT105))
            grid.append({"symbol": sym, **{k: v for k, v in s.items() if k != "monthly"}, "qualifies": qualifies(s)})
            g = summarise(*monthly(ns, *FIT105, gross=True))
            gross.append({"symbol": sym, **{k: v for k, v in g.items() if k != "monthly"}})
        save(OUT105 / "fit.json", {"grid": grid})
        save(OUT105 / "gross.json", {"grid": gross})
        ok = [g for g in grid if g["qualifies"]]
        frozen = max(ok, key=lambda g: g["sharpe"])["symbol"] if ok else None
        save(OUT105 / "frozen.json", {"straddle": frozen})
        print(json.dumps({"fit": grid, "gross": gross, "frozen": frozen})[:4000])
    elif stage == "test":
        sym = json.loads((OUT105 / "frozen.json").read_text())["straddle"]
        if not sym:
            print("nothing frozen")
            return
        ns = nights(sym, days, book)
        s = summarise(*monthly(ns, *TEST105))
        s2 = summarise(*monthly(nights(sym, days, book, 2.0), *TEST105))
        out: dict[str, Any] = {"symbol": sym, **s, "bar": ALPHA105,
               "passes": bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA105),
               "twice_costs": {k: s2[k] for k in ("ann_return", "t_nw", "p_one_sided")},
               "2021_2023": summarise(*monthly(ns, 202101, 202312))["ann_return"],
               "2024_on": summarise(*monthly(ns, 202401, 202612))["ann_return"]}  # fmt: skip
        save(OUT105 / "test.json", out)
        print(json.dumps({k: v for k, v in out.items() if k != "monthly"}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
