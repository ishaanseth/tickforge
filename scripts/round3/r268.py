"""Round 268: selling stocks dropped from the F&O segment (docs/round268_plan.md), India idea 372.

A stock is being dropped when, on a day a new far expiry month appears for most stocks, it had the old far month the
day before but gets no contract in the new one, and this holds on three consecutive available F&O files. From the
close of the next F&O day, its nearest remaining stock future is sold (optionally against a long Nifty future of equal
notional) until its last contract expires. Equal weight across live events, cash otherwise.

Usage: python r268.py nifty | check | fit | test
"""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import r251
from pit import judge
from r3common import ROOT, monthly, qualifies, save, summarise

OUT268 = ROOT / "results" / "round268"
FO = ROOT / "data" / "nsefo"
NIFTY268 = ROOT / "data" / "india" / "nifty268.pkl"
N_TESTS268 = 373  # India idea 372; bar as given for this round
ALPHA268 = 0.05 / N_TESTS268
FIT268 = (20160701, 20201231)
TEST268 = (20210101, 20261130)
PERSIST = 3  # consecutive available files without the new far month
MIN_EVENTS = 30
PRIOR = 120  # share days before D for the past-loser description
GRID = (False, True)  # hedged with a long Nifty future?

FutDay = dict[str, list[tuple[int, float, float]]]


# ------------------------------------------------------------------ Nifty future


def parse_nifty(text: str) -> dict[int, float]:
    """expiry yyyymmdd -> close of the NIFTY index futures in one F&O file."""
    lines = text.splitlines()
    head = [h.strip() for h in lines[0].split(",")]
    ix = {h: i for i, h in enumerate(head)}
    new = "TckrSymb" in ix
    out: dict[int, float] = {}
    keep = [ln for ln in lines[1:] if "NIFTY," in ln and ("IDF," in ln if new else ln.startswith("FUTIDX"))]
    for r in csv.reader(io.StringIO("\n".join(keep))):
        try:
            if new:
                if r[ix["TckrSymb"]] != "NIFTY" or r[ix["FinInstrmTp"]] != "IDF":
                    continue
                exp, c = int(r[ix["XpryDt"]].replace("-", "")), float(r[ix["ClsPric"]] or 0)
            else:
                if r[ix["SYMBOL"]] != "NIFTY" or r[ix["INSTRUMENT"]] != "FUTIDX":
                    continue
                exp, c = int(pd.Timestamp(r[ix["EXPIRY_DT"]]).strftime("%Y%m%d")), float(r[ix["CLOSE"]] or 0)
        except (ValueError, IndexError, KeyError):
            continue
        if c > 0:
            out[exp] = c
    return out


def nifty_futures() -> dict[int, dict[int, float]]:
    if NIFTY268.exists():
        cached: dict[int, dict[int, float]] = pd.read_pickle(NIFTY268)  # noqa: S301 (our own cache)
        return cached
    out = {}
    for f in sorted(FO.glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            out[int(f.stem)] = parse_nifty(z.read(z.namelist()[0]).decode("utf-8", "replace"))
    pd.to_pickle(out, NIFTY268)
    return out


def index_returns(dates: np.ndarray, nf: dict[int, dict[int, float]]) -> tuple[np.ndarray, np.ndarray]:
    """(daily Nifty-future return on the share calendar, NaN where none; True on days with a Nifty expiry in
    (previous share day, today]). Held contract: nearest expiring after the previous file day; gaps bridged."""
    ret = np.full(len(dates), np.nan)
    prev: int | None = None
    for k, d in enumerate(dates.tolist()):
        today = nf.get(d)
        if not today:
            continue
        if prev is not None:
            held = [e for e in nf[prev] if e > prev]
            if held:
                e = min(held)
                if e in today:
                    ret[k] = today[e] / nf[prev][e] - 1.0
        prev = d
    exps = sorted({e for v in nf.values() for e in v})
    return ret, rolls_on(dates, exps)


def rolls_on(dates: np.ndarray, exps: list[int]) -> np.ndarray:
    """True on share day k when some expiry e has dates[k-1] < e <= dates[k]."""
    out = np.zeros(len(dates), dtype=bool)
    for e in exps:
        k = int(np.searchsorted(dates, e, side="left"))
        if k < len(dates):
            out[k] = True
    return out


# ------------------------------------------------------------------ events


@dataclass(frozen=True)
class Event:
    first: int  # the file day the new far month appeared without this stock
    detect: int  # D, the third consecutive file without it
    sym: str
    expiries: tuple[int, ...]  # its contracts listed on D


def far_month(day: dict[str, set[int]]) -> int:
    """Largest expiry month that at least half of the listed symbols carry (0 if none)."""
    n = len(day)
    c = Counter(m for ms in day.values() for m in ms)
    for m in sorted(c, reverse=True):
        if 2 * c[m] >= n:
            return m
    return 0


def detect(fu: dict[int, FutDay]) -> list[Event]:
    days = sorted(fu)
    mon = [{s: {e // 100 for e, _, _ in rows} for s, rows in fu[d].items() if rows} for d in days]
    far = [far_month(m) for m in mon]
    out = []
    for i in range(1, len(days) - PERSIST + 1):
        if far[i] <= far[i - 1]:
            continue
        for s in sorted(mon[i]):
            if far[i - 1] not in mon[i - 1].get(s, set()):
                continue
            if all(s in mon[j] and mon[j][s] and far[i] not in mon[j][s] for j in range(i, i + PERSIST)):
                dd = days[i + PERSIST - 1]
                exps = tuple(sorted({e for e, _, _ in fu[dd][s]}))
                out.append(Event(days[i], dd, s, exps))
    return out


def schedule(ev: Event, dates: np.ndarray, files: set[int]) -> tuple[int, int, list[int]] | None:
    """(t1, X, roll days) as share-calendar indices: entry at the close of t1, live on t1 < k <= X; None if no trade."""
    after = [k for k in range(int(np.searchsorted(dates, ev.detect, side="right")), len(dates))
             if int(dates[k]) in files][:1]  # fmt: skip
    if not after:
        return None
    t1 = after[0]
    x = int(np.searchsorted(dates, ev.expiries[-1], side="left"))
    if x >= len(dates) or t1 >= x:
        return None
    rolls = [k for k in (int(np.searchsorted(dates, e, side="left")) for e in ev.expiries[:-1]) if t1 < k < x]
    return t1, x, rolls


# ------------------------------------------------------------------ book


@dataclass
class Book:
    dates: np.ndarray
    w: np.ndarray  # T x E weights of live events
    r: np.ndarray  # T x E stock-futures returns (NaN where none)
    rolls: list[list[int]]  # per event, roll days
    nifty: np.ndarray  # T
    nifty_roll: np.ndarray  # T bool


def make_book(dates: np.ndarray, fret: np.ndarray, col: dict[str, int], events: list[Event], files: set[int],
              nifty: np.ndarray, nifty_roll: np.ndarray) -> tuple[Book, list[Event]]:  # fmt: skip
    kept, sch = [], []
    for ev in events:
        s = schedule(ev, dates, files)
        if s is not None and ev.sym in col:
            kept.append(ev)
            sch.append(s)
    live = np.zeros((len(dates), len(kept)), dtype=bool)
    r = np.full((len(dates), len(kept)), np.nan)
    for e, (ev, (t1, x, _)) in enumerate(zip(kept, sch, strict=True)):
        live[t1 + 1 : x + 1, e] = True
        r[:, e] = fret[:, col[ev.sym]]
    n = live.sum(axis=1, keepdims=True)
    w = np.where(live, 1.0 / np.maximum(n, 1), 0.0)
    return Book(dates, w, r, [s[2] for s in sch], nifty, nifty_roll), kept


def legs(b: Book, scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(stock leg before costs, its costs, Nifty leg before costs, its costs), daily, per rupee of the short side."""
    half = r251.round_trip(scale) / 2.0
    stock = -(b.w * np.nan_to_num(b.r)).sum(axis=1)
    wn = np.vstack([b.w, np.zeros((1, b.w.shape[1]))])
    cs = half * np.abs(wn[1:] - wn[:-1]).sum(axis=1)
    for e, ks in enumerate(b.rolls):
        for k in ks:
            cs[k] += 2.0 * half * b.w[k, e]
    big = (b.w.sum(axis=1) > 0).astype(float)
    nifty = big * np.nan_to_num(b.nifty)
    bn = np.r_[big, 0.0]
    cn = half * np.abs(bn[1:] - bn[:-1]) + 2.0 * half * big * bn[1:] * b.nifty_roll
    return stock, cs, nifty, cn


def daily(b: Book, hedged: bool, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    s, cs, n, cn = legs(b, scale)
    if gross:
        cs, cn = 0 * cs, 0 * cn
    return np.asarray(s - cs + (n - cn if hedged else 0.0), dtype=np.float64)


def event_returns(b: Book, kept: list[Event], hedged: bool) -> list[float]:
    """Each event's own compounded return from entry to exit, before costs."""
    out = []
    for e in range(len(kept)):
        on = b.w[:, e] > 0
        x = -np.nan_to_num(b.r[on, e]) + (np.nan_to_num(b.nifty[on]) if hedged else 0.0)
        out.append(float(np.prod(1.0 + x) - 1.0))
    return out


def prior_rank(kept: list[Event], dates: np.ndarray, sret: np.ndarray, col: dict[str, int],
               fu: dict[int, FutDay]) -> list[float]:  # fmt: skip
    """Percentile of each event stock's 120-share-day return up to D among stocks with futures on D."""
    cum = np.vstack([np.zeros((1, sret.shape[1])), np.cumsum(np.log1p(np.nan_to_num(sret)), axis=0)])
    out = []
    for ev in kept:
        k = int(np.searchsorted(dates, ev.detect))
        if k >= len(dates) or int(dates[k]) != ev.detect or k < PRIOR:
            continue
        past = cum[k + 1] - cum[k + 1 - PRIOR]
        js = [col[s] for s in fu[ev.detect] if s in col]
        own = past[col[ev.sym]]
        out.append(float((past[js] < own).mean()))
    return out


# ------------------------------------------------------------------ stages


def series(b: Book, hedged: bool, lo: int, hi: int, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, ...]:
    return monthly(b.dates, daily(b, hedged, scale, gross), lo, hi)


def load_all() -> dict[str, Any]:
    fu = r251.futures()
    dates, syms, sret = r251.share_returns()
    fret, _ = r251.futures_returns(dates, syms, sret)
    col = {str(s): j for j, s in enumerate(syms)}
    nret, nroll = index_returns(dates, nifty_futures())
    events = detect(fu)
    b, kept = make_book(dates, fret, col, events, set(fu), nret, nroll)
    return {"fu": fu, "dates": dates, "sret": sret, "col": col, "events": events, "book": b, "kept": kept}


def in_window(ev: Event, lo: int, hi: int) -> bool:
    return lo <= ev.detect <= hi


def name(hedged: bool) -> str:
    return "hedged" if hedged else "unhedged"


def main(stage: str) -> None:
    OUT268.mkdir(parents=True, exist_ok=True)
    if stage == "nifty":
        nifty_futures()
        return
    z = load_all()
    b, kept, dates = z["book"], z["kept"], z["dates"]
    if stage == "check":
        usable = [e for e, ev in enumerate(kept) if np.isfinite(b.r[b.w[:, e] > 0, e]).any()]
        fit_ev = [e for e in usable if in_window(kept[e], *FIT268)]
        fit_days = (dates >= FIT268[0]) & (dates <= FIT268[1])
        live = b.w > 0
        nlive = live.sum(axis=1)
        miss = float((live & ~np.isfinite(b.r)).sum() / max(live.sum(), 1))
        per_year = Counter(kept[e].detect // 10000 for e in usable)
        res: dict[str, Any] = {
            "events_detected": len(z["events"]),
            "events_traded": len(kept),
            "events_usable": len(usable),
            "fit_events": len(fit_ev),
            "per_year": {str(k): v for k, v in sorted(per_year.items())},
            "missing_share_of_live_event_days": miss,
            "median_live_when_any": float(np.median(nlive[nlive > 0])) if (nlive > 0).any() else 0.0,
            "share_fit_days_live": float((nlive[fit_days] > 0).mean()),
            "ok": len(fit_ev) >= MIN_EVENTS,
            "events": [[kept[e].first, kept[e].detect, kept[e].sym, kept[e].expiries[-1]] for e in usable],
        }
        save(OUT268 / "data_check.json", res)
        print(json.dumps({k: v for k, v in res.items() if k != "events"}, indent=1))
        return
    if not json.loads((OUT268 / "data_check.json").read_text())["ok"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage == "fit":
        rows, gross = [], []
        fit_kept = [e for e, ev in enumerate(kept) if in_window(ev, *FIT268)]
        for h in GRID:
            m, r = series(b, h, *FIT268)
            s = summarise(m, r)
            s_leg, cs, n_leg, cn = legs(b)
            ms, rs = monthly(dates, s_leg - cs, *FIT268)
            mn, rn = monthly(dates, n_leg - cn, *FIT268)
            evr = event_returns(b, kept, h)
            row = {"setting": name(h), **s, "qualifies": qualifies(s),
                   "stock_leg": summarise(ms, rs), "nifty_leg": summarise(mn, rn) if h else None,
                   "event_mean_before_costs": float(np.mean([evr[e] for e in fit_kept])),
                   "event_median_before_costs": float(np.median([evr[e] for e in fit_kept])),
                   "monthly": [[int(a), float(c)] for a, c in zip(m, r, strict=True)]}  # fmt: skip
            rows.append(row)
            mg, rg = series(b, h, *FIT268, gross=True)
            gross.append({"setting": name(h), **summarise(mg, rg)})
            print("fit", name(h), round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "gross", round(gross[-1]["ann_return"], 4))  # fmt: skip
        ranks = prior_rank([kept[e] for e in fit_kept], dates, z["sret"], z["col"], z["fu"])
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT268 / "fit.json", {"grid": rows, "prior_120d_percentile_mean": float(np.mean(ranks)),
                                   "prior_120d_percentile_n": len(ranks)})  # fmt: skip
        save(OUT268 / "gross.json", gross)
        save(OUT268 / "frozen.json", {"setting": None if best is None else best["setting"]})
        return
    if stage == "test":
        rule = json.loads((OUT268 / "frozen.json").read_text())["setting"]
        if rule is None:
            raise SystemExit("nothing qualified on the fit, so nothing is tested")
        h = rule == "hedged"
        m, r = series(b, h, *TEST268)
        _, r15 = series(b, h, *TEST268, scale=1.5)
        _, r2 = series(b, h, *TEST268, scale=2.0)
        s_leg, cs, n_leg, cn = legs(b)
        half = len(m) // 2
        out = {
            "rule": rule,
            **judge(m, r, r15, ALPHA268),
            "double_costs": summarise(m, r2),
            "first_half": summarise(m[:half], r[:half]),
            "second_half": summarise(m[half:], r[half:]),
            "stock_leg": summarise(*monthly(dates, s_leg - cs, *TEST268)),
            "nifty_leg": summarise(*monthly(dates, n_leg - cn, *TEST268)) if h else None,
            "gross": summarise(*series(b, h, *TEST268, gross=True)),
            "monthly": [[int(a), float(c)] for a, c in zip(m, r, strict=True)],
        }
        save(OUT268 / "test_exclusion.json", out)
        print({k: out[k] for k in ("ann_return", "t_nw", "p_one_sided", "p_bootstrap", "years_up", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
