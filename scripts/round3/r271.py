"""Round 271: back to normal trading (BE to EQ) and buying after IPO anchor unlocks (docs/round271_plan.md).

India ideas 375 and 376.

Usage: python r271.py scan | check | fit | gross | test | describe
"""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from datetime import timedelta
from typing import Any

import numpy as np
import ohlc250
import r250
from pit import judge
from r3common import ROOT, save, summarise
from r5common import build, to_date, to_int

OUT271 = ROOT / "results" / "round271"
CACHE271 = ROOT / "data" / "india" / "series271.json"
N_TESTS271 = 376  # 374 India tests to round 270, ideas 375 and 376 here
ALPHA271 = 0.05 / N_TESTS271
FIT = {"be_eq": (201001, 202012), "anchor": (201307, 202012)}
TEST271 = (202101, 202611)
GRID = (10, 20)
MIN_EVENTS = 40
MIN_BE_LINES, RECENT_BE = 20, 5
FIRST_ISIN, SEEN_UNTIL = 20130102, 20130630
LIST_VALUE = 1e8  # Rs 10 crore traded on the listing day
ALLOT_LAG = 2  # allotment = 2 file days before listing
UNLOCK_DAYS, UNLOCK_90, SPLIT_FROM = 30, 90, 20220411
ANCHOR_DELAY = 5  # buy at the close 5 file days after the unlock day
MAX_LOG_MOVE = 0.4
STAMP, STT, EXCH, SEBI, BROKER, GST, SLIP = 0.00015, 0.001, 0.0000297, 0.000001, 0.0001, 0.18, 0.001  # round 258


def side_costs(scale: float = 1.0) -> tuple[float, float]:
    """(buy, sell) cost per rupee of a delivery trade, as round 258."""
    fees = (EXCH + SEBI + BROKER) * (1 + GST)
    return scale * (STAMP + STT + fees + SLIP), scale * (STT + fees + SLIP)


def parse271(text: str) -> list[dict[str, Any]]:
    """Every line of one share file: symbol, series, ISIN ('' before 2013), close, previous close, rupees traded."""
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows)]
    ix = {h: i for i, h in enumerate(head)}
    if "TckrSymb" in ix:
        keys = ("TckrSymb", "SctySrs", "ISIN", "ClsPric", "PrvsClsgPric", "TtlTrfVal")
    else:
        keys = ("SYMBOL", "SERIES", "ISIN", "CLOSE", "PREVCLOSE", "TOTTRDVAL")
    out = []
    for r in rows:
        if len(r) < len(head) - 1:
            continue
        g = [r[ix[k]].strip() if k in ix and ix[k] < len(r) else "" for k in keys]
        try:
            c, p, v = float(g[3]), float(g[4]), float(g[5])
        except ValueError:
            c, p, v = np.nan, np.nan, np.nan
        out.append({"sym": g[0], "series": g[1], "isin": g[2], "c": c, "p": p, "v": v})
    return out


def read_file(path: Any) -> list[dict[str, Any]]:
    with zipfile.ZipFile(path) as z:
        return parse271(z.read(z.namelist()[0]).decode("utf-8", "replace"))


class BeEvents:
    """BE-to-EQ events, fed one file at a time in file order (plan, idea 375)."""

    def __init__(self) -> None:
        self.count: dict[str, int] = {}  # BE lines since the last EQ line
        self.last_be: dict[str, int] = {}
        self.i = 0
        self.out: list[dict[str, Any]] = []

    def add(self, d: int, eq: set[str], be: set[str]) -> None:
        for s in eq:
            if self.count.get(s, 0) >= MIN_BE_LINES and self.last_be.get(s, -99) >= self.i - RECENT_BE:
                self.out.append({"day": d, "sym": s})
            self.count[s] = 0
        for s in be - eq:
            self.count[s] = self.count.get(s, 0) + 1
            self.last_be[s] = self.i
        self.i += 1


class Listings:
    """First EQ or BE line of a new company ISIN with an unseen symbol (plan, idea 376), any size."""

    def __init__(self) -> None:
        self.seen_isin: set[str] = set()
        self.seen_sym: set[str] = set()
        self.out: list[dict[str, Any]] = []

    def add(self, d: int, rows: list[dict[str, Any]]) -> None:
        if d >= FIRST_ISIN:
            for r in rows:
                new = r["isin"].startswith("INE") and r["isin"] not in self.seen_isin and r["sym"] not in self.seen_sym
                if d > SEEN_UNTIL and new and r["series"] in ("EQ", "BE"):
                    self.out.append({"day": d, "sym": r["sym"], "isin": r["isin"], "series": r["series"],
                                     "p": r["p"], "v": r["v"]})  # fmt: skip
            self.seen_isin.update(r["isin"] for r in rows if r["isin"])
        self.seen_sym.update(r["sym"] for r in rows)


def scan() -> dict[str, Any]:
    """One pass over the share files: idea 375's events, idea 376's listings and every BE line's returns."""
    bee, lst = BeEvents(), Listings()
    be_ret: dict[str, dict[str, float]] = {}
    for f in sorted(ohlc250.CM.glob("*.zip")):
        d = int(f.stem)
        rows = read_file(f)
        bee.add(d, {r["sym"] for r in rows if r["series"] == "EQ"}, {r["sym"] for r in rows if r["series"] == "BE"})
        lst.add(d, rows)
        day = {}
        for r in rows:
            if r["series"] == "BE" and r["c"] > 0 and r["p"] > 0:
                day[r["sym"]] = float(r["c"] / r["p"] - 1.0)
        be_ret[str(d)] = day
    out = {"be_eq": bee.out, "listings": lst.out, "be_ret": be_ret}
    CACHE271.write_text(json.dumps(out))
    return out


def unlock_events(dates: np.ndarray, lists: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Unlock days of each listing that passes the size floor, with the file index of the purchase."""
    di = {int(d): i for i, d in enumerate(dates)}
    out = []
    for e in lists:
        i = di.get(int(e["day"]))
        if i is None or i < ALLOT_LAG or not e["v"] >= LIST_VALUE:
            continue
        allot = to_date(int(dates[i - ALLOT_LAG]))
        spans = [UNLOCK_DAYS] + ([UNLOCK_90] if e["day"] >= SPLIT_FROM else [])
        for span in spans:
            u = int(np.searchsorted(dates, to_int(allot + timedelta(days=span))))
            if u + ANCHOR_DELAY < len(dates):
                out.append({"sym": e["sym"], "list_day": int(e["day"]), "span": span, "unlock": int(dates[u]),
                            "buy": u + ANCHOR_DELAY})  # fmt: skip
    return out


def returns_panel() -> tuple[np.ndarray, dict[str, int], np.ndarray, np.ndarray]:
    """(dates, symbol -> column, split-adjusted EQ returns with big moves at zero, EQ line present)."""
    z = ohlc250.load()
    p = r250.adjusted_prev(z)
    c = z["close"].astype(np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.log(c / p)
    lr = np.where(np.abs(lr) > MAX_LOG_MOVE, 0.0, lr)
    col = {str(s): j for j, s in enumerate(z["symbols"])}
    return z["dates"].astype(int), col, np.nan_to_num(np.expm1(lr)), np.isfinite(c)


def day_return(k: int, sym: str, panel: tuple[Any, ...], be_ret: dict[str, dict[str, float]]) -> float:
    dates, col, sret, has_eq = panel
    j = col.get(sym)
    if j is not None and has_eq[k, j]:
        return float(sret[k, j])
    r = be_ret.get(str(int(dates[k])), {}).get(sym)
    if r is None or not np.isfinite(r) or abs(np.log1p(r)) > MAX_LOG_MOVE:
        return 0.0
    return float(r)


def book(buys: list[tuple[int, str]], hold: int, rets: Any, n_days: int, scale: float = 1.0,
         gross: bool = False) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """(daily book return, invested mask): equal weight over open positions, cash otherwise.

    buys: (file index of the purchase close, symbol); rets(k, sym) is the share's return on file day k."""
    cb, cs = (0.0, 0.0) if gross else side_costs(scale)
    pnl, npos = np.zeros(n_days), np.zeros(n_days)
    for b, sym in buys:
        if b + hold >= n_days or b < 0:
            continue
        for k in range(b + 1, b + hold + 1):
            r = rets(k, sym)
            if k == b + 1:
                r -= cb
            if k == b + hold:
                r -= cs
            pnl[k] += r
            npos[k] += 1
    held = npos > 0
    return np.where(held, pnl / np.maximum(npos, 1), 0.0), held


class Data:
    def __init__(self) -> None:
        cache = json.loads(CACHE271.read_text())
        self.panel = returns_panel()
        self.dates = self.panel[0]
        self.be_ret = cache["be_ret"]
        di = {int(d): i for i, d in enumerate(self.dates)}
        self.ev375 = [e for e in cache["be_eq"] if e["day"] >= 20100101 and e["day"] in di]
        self.buys = {"be_eq": [(di[e["day"]] + 1, e["sym"]) for e in self.ev375]}
        self.ev376 = unlock_events(self.dates, cache["listings"])
        self.buys["anchor"] = [(e["buy"], e["sym"]) for e in self.ev376]
        m = build("nifty")
        mk = dict(zip(m.dates.astype(int).tolist(), np.nan_to_num(m.rc).tolist(), strict=True))
        self.nifty = np.array([mk.get(int(d), 0.0) for d in self.dates])

    def rets(self, k: int, sym: str) -> float:
        return day_return(k, sym, self.panel, self.be_ret)

    def run(self, idea: str, hold: int, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
        return book(self.buys[idea], hold, self.rets, len(self.dates), scale, gross)


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def in_window(day: int, win: tuple[int, int]) -> bool:
    return win[0] <= day // 100 <= win[1]


def main(stage: str) -> None:
    OUT271.mkdir(parents=True, exist_ok=True)
    if stage == "scan":
        found = scan()
        print(len(found["be_eq"]), "BE-to-EQ events,", len(found["listings"]), "listings")
        return
    data = Data()
    if stage == "check":
        fit375 = [e for e in data.ev375 if in_window(e["day"], FIT["be_eq"])]
        fit376 = [e for e in data.ev376 if in_window(int(data.dates[e["buy"]]), FIT["anchor"])]
        res = {"be_eq": {"events_fit": len(fit375), "events_all": len(data.ev375), "ok": len(fit375) >= MIN_EVENTS},
               "anchor": {"unlock_events_fit": len(fit376), "unlock_events_all": len(data.ev376),
                          "listings_fit": len({e["sym"] for e in fit376}),
                          "day90_events_all": sum(e["span"] == UNLOCK_90 for e in data.ev376),
                          "ok": len(fit376) >= MIN_EVENTS}}  # fmt: skip
        save(OUT271 / "data_check.json", res)
        print(res)
        return
    check = json.loads((OUT271 / "data_check.json").read_text())
    ideas = [k for k in FIT if check[k]["ok"]]
    if stage in ("fit", "gross"):
        out: dict[str, Any] = {}
        for idea in ideas:
            rows = []
            for h in GRID:
                days, held = data.run(idea, h, gross=stage == "gross")
                s = summarise(*r250.monthly(data.dates, days, *FIT[idea]))
                nifty = summarise(*r250.monthly(data.dates, np.where(held, data.nifty, 0.0), *FIT[idea]))
                sel = (data.dates // 100 >= FIT[idea][0]) & (data.dates // 100 <= FIT[idea][1])
                rows.append({"hold": h, **s, "qualifies": qualifies(s), "days_invested": float(held[sel].mean()),
                             "nifty_same_days": {k: nifty[k] for k in ("ann_return", "sharpe", "t_nw")}})  # fmt: skip
                print(stage, idea, h, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
            out[idea] = rows
        if stage == "gross":
            save(OUT271 / "gross.json", {k: [{"hold": q["hold"], "ann_return_before_costs": q["ann_return"],
                                              "t_nw": q["t_nw"]} for q in v] for k, v in out.items()})  # fmt: skip
            return
        save(OUT271 / "fit.json", out)
        frozen = {}
        for idea, rows in out.items():
            best = max((q for q in rows if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
            frozen[idea] = None if best is None else best["hold"]
        save(OUT271 / "frozen.json", frozen)
        print(frozen)
    elif stage == "test":
        frozen = json.loads((OUT271 / "frozen.json").read_text())
        for idea, h in frozen.items():
            if h is None:
                continue
            m, x = r250.monthly(data.dates, data.run(idea, h)[0], *TEST271)
            _, x15 = r250.monthly(data.dates, data.run(idea, h, 1.5)[0], *TEST271)
            _, x2 = r250.monthly(data.dates, data.run(idea, h, 2.0)[0], *TEST271)
            v = judge(m, x, x15, ALPHA271)
            half = len(m) // 2
            v["costs_x2"] = {k: summarise(m, x2)[k] for k in ("ann_return", "p_one_sided")}
            v["halves"] = [{k: summarise(m[a:b], x[a:b])[k] for k in ("ann_return", "t_nw")}
                           for a, b in ((0, half), (half, len(m)))]  # fmt: skip
            save(
                OUT271 / f"test_{idea}.json",
                {"idea": idea, "hold": h, **v, "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]},
            )
            print(idea, {k: v[k] for k in ("ann_return", "t_nw", "p_one_sided", "p_bootstrap", "passes")})
    elif stage == "describe":
        frozen = json.loads((OUT271 / "frozen.json").read_text())
        out = {}
        for idea, h in frozen.items():
            if h is None:
                continue
            days, held = data.run(idea, h)
            m, x = r250.monthly(data.dates, days, *TEST271)
            _, ns = r250.monthly(data.dates, np.where(held, data.nifty, 0.0), *TEST271)
            _, nb = r250.monthly(data.dates, data.nifty, *TEST271)
            beta = float(np.cov(x, nb)[0, 1] / np.var(nb, ddof=1))
            sel = (data.dates // 100 >= TEST271[0]) & (data.dates // 100 <= TEST271[1])
            out[idea] = {"hold": h, "days_invested": float(held[sel].mean()),
                         "nifty_same_days": {k: summarise(m, ns)[k] for k in ("ann_return", "sharpe", "t_nw")},
                         "nifty_all_days": {k: summarise(m, nb)[k] for k in ("ann_return", "sharpe")},
                         "beta_to_nifty": beta,
                         "after_beta": {k: summarise(m, x - beta * nb)[k] for k in ("ann_return", "t_nw")}}  # fmt: skip
        save(OUT271 / "test_description.json", out)
        print(out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
