"""Round 8 (see docs/round8_plan.md): picking Indian stocks from NSE's daily share price files.

Every rule holds an equal-weight basket of stocks, left to drift between monthly rebalances, and
shorts Nifty futures of the same value. Signals use prices up to a month's last trading day t, the
basket is bought at the close of day t + 1 and earns from day t + 2.
Usage: python r8.py download | splits | check | fit | freeze | test
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
import warnings
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, excess_over_market, monthly, qualifies, save, summarise
from r5common import LAST_DAY5, Mkt, build, market, side_costs

DATA8 = ROOT / "data" / "nsecm"
OUT8 = ROOT / "results" / "round8"
OLD_URL = "https://nsearchives.nseindia.com/content/historical/EQUITIES/{y}/{mon}/cm{d}{mon}{y}bhav.csv.zip"
NEW_URL = "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{ymd}_F_0000.csv.zip"
MTO_URL = "https://nsearchives.nseindia.com/archives/equities/mto/MTO_{dmy}.DAT"
SPLIT_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={now}&interval=1mo&events=split"
SPLIT_WINDOW = 3  # trading days either side of Yahoo's date
SPLIT_MATCH = 0.25  # the day's close over previous close must be within 25% of the split's price ratio
NEW_FROM = 20240708
FIRST_DAY = 20071001

FIT8 = (20090101, 20161231)
TEST_START8 = 20170101
N_TESTS8 = 53  # 47 tests in rounds 1 to 7 and the fund test, 6 ideas here
ALPHA8 = 0.05 / N_TESTS8

SERIES = ("EQ", "BE", "BZ")
UNIVERSE = 200
HISTORY = 250
MIN_HISTORY = 230
VALUE_DAYS = 120
MAX_FILL = 5
DELIST_LOSS = 0.30
MAX_DAY_MOVE = 0.40

# Costs at 2026 rates, a share of the value traded.
STT_CASH = 0.001
STAMP_CASH = 0.00015
NSE_CASH = 0.0000297
SEBI = 10 / 1e7
GST = 0.18
SLIP8 = 0.001


def stock_costs(scale: float = 1.0) -> tuple[float, float]:
    """(cost per rupee bought, cost per rupee sold) for delivery trades in shares."""
    fees = (NSE_CASH + SEBI) * (1 + GST)
    return scale * (STT_CASH + STAMP_CASH + fees + SLIP8), scale * (STT_CASH + fees + SLIP8)


# ------------------------------------------------------------------ reading NSE files


@dataclass(frozen=True)
class Row:
    isin: str
    symbol: str
    series: str
    close: float
    prev: float
    value: float  # rupees traded


def parse_cm(text: str) -> list[Row]:
    """Shares in the EQ, BE and BZ series with a positive close and previous close, from either format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return []
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        f = {
            "sym": "SYMBOL", "ser": "SERIES", "cl": "CLOSE", "pv": "PREVCLOSE", "val": "TOTTRDVAL", "isin": "ISIN",
        }  # fmt: skip
    elif "SctySrs" in keys:
        f = {
            "sym": "TckrSymb", "ser": "SctySrs", "cl": "ClsPric", "pv": "PrvsClsgPric",
            "val": "TtlTrfVal", "isin": "ISIN",
        }  # fmt: skip
    else:
        raise ValueError("unknown bhavcopy format")
    out: dict[str, Row] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g[f["ser"]] not in SERIES:
            continue
        try:
            close, prev, value = float(g[f["cl"]]), float(g[f["pv"]]), float(g[f["val"]] or 0)
        except ValueError:
            continue
        if close <= 0 or prev <= 0:
            continue
        row = Row(g.get(f["isin"], ""), g[f["sym"]], g[f["ser"]], close, prev, value)
        key = row.isin or row.symbol  # files before late 2010 carry no ISIN
        if key not in out or row.series == "EQ":
            out[key] = row
    return list(out.values())


def parse_mto(text: str) -> dict[tuple[str, str], float]:
    """Delivered share of traded quantity, by (symbol, series), from NSE's MTO file."""
    out = {}
    for line in text.splitlines():
        parts = [s.strip() for s in line.split(",")]
        if len(parts) < 6 or parts[0] != "20":
            continue
        try:
            traded, delivered = float(parts[4]), float(parts[5])
        except ValueError:
            continue
        if traded > 0:
            out[(parts[2], parts[3])] = min(max(delivered / traded, 0.0), 1.0)
    return out


def cm_urls(d: int) -> list[str]:
    dt = datetime.strptime(str(d), "%Y%m%d")
    old = OLD_URL.format(y=dt.year, mon=dt.strftime("%b").upper(), d=dt.strftime("%d"))
    new = NEW_URL.format(ymd=d)
    return [new, old] if d >= NEW_FROM else [old, new]


def mto_url(d: int) -> str:
    return MTO_URL.format(dmy=datetime.strptime(str(d), "%Y%m%d").strftime("%d%m%Y"))


def read_cm(d: int, data_dir: Path = DATA8) -> list[Row] | None:
    path = data_dir / "cm" / f"{d}.zip"
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return parse_cm(z.read(name).decode("utf-8", "replace"))


def read_mto(d: int, data_dir: Path = DATA8) -> dict[tuple[str, str], float] | None:
    path = data_dir / "mto" / f"{d}.DAT"
    return parse_mto(path.read_text("utf-8", "replace")) if path.exists() else None


# ------------------------------------------------------------------ the panel


@dataclass
class Panel:
    dates: np.ndarray  # trading days, from round 5's Nifty calendar
    isin: list[str]
    close: np.ndarray  # (day, stock) close in rupees, NaN when not traded
    ret: np.ndarray  # (day, stock) close over the file's previous close, less 1; NaN when not traded
    value: np.ndarray  # (day, stock) rupees traded, 0 when not traded
    eq: np.ndarray  # (day, stock) traded in the EQ series
    deliv: np.ndarray  # (day, stock) delivered share of traded quantity, NaN if absent
    have: np.ndarray  # (day,) a share price file exists
    mkt: np.ndarray  # (day,) Nifty futures' excess return
    nifty_rc: np.ndarray  # (day,) Nifty close to close
    expiry: np.ndarray  # indices of F&O expiry days
    cost_scale: float = 1.0
    big_moves: int = 0  # adjusted daily moves beyond MAX_DAY_MOVE before they were set to zero
    big_at: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), np.int64))  # (day, stock) of each
    symbol: list[str] = field(default_factory=list)  # each stock's latest NSE symbol
    splits_applied: int = 0
    splits_unmatched: int = 0
    last_traded: np.ndarray = field(default_factory=lambda: np.zeros(0, np.int64))  # (stock,) last day with a price

    def __post_init__(self) -> None:
        if len(self.last_traded) != len(self.isin):
            ok = np.isfinite(self.close)
            idx = np.arange(len(self.dates))[:, None]
            self.last_traded = np.where(ok, idx, -1).max(axis=0) if ok.size else np.zeros(0, np.int64)


def parse_splits(obj: dict[str, Any]) -> list[tuple[int, float]]:
    """(YYYYMMDD in the exchange's time zone, shares after over shares before) from a Yahoo chart response."""
    res = (obj.get("chart") or {}).get("result") or []
    if not res:
        return []
    off = int(res[0].get("meta", {}).get("gmtoffset", 0))
    out = []
    for e in ((res[0].get("events") or {}).get("splits") or {}).values():
        num, den = float(e["numerator"]), float(e["denominator"])
        if num > 0 and den > 0 and num != den:
            d = datetime.fromtimestamp(int(e["date"]) + off, tz=timezone.utc)
            out.append((d.year * 10000 + d.month * 100 + d.day, num / den))
    return sorted(out)


def read_splits(data_dir: Path = DATA8) -> dict[str, list[tuple[int, float]]]:
    out = {}
    for f in sorted((data_dir / "splits").glob("*.json")):
        try:
            out[f.stem] = parse_splits(json.loads(f.read_text()))
        except (KeyError, ValueError, TypeError):
            out[f.stem] = []
    return out


def apply_splits(
    dates: np.ndarray,
    close: np.ndarray,
    prev: np.ndarray,
    col: dict[str, int],
    splits: dict[str, list[tuple[int, float]]],
) -> tuple[int, int]:
    """Divide the previous close by the ratio on each split's ex-date, found near Yahoo's date. Changes prev."""
    applied = unmatched = 0
    for isin, events in splits.items():
        j = col.get(isin)
        if j is None:
            continue
        for d, ratio in events:
            k = int(np.searchsorted(dates, d))
            best = None
            for i in range(max(k - SPLIT_WINDOW, 0), min(k + SPLIT_WINDOW + 1, len(dates))):
                c, pv = close[i, j], prev[i, j]
                near = best is None or abs(i - k) < abs(best - k)
                if near and np.isfinite(c) and np.isfinite(pv) and abs(c / pv * ratio - 1.0) < SPLIT_MATCH:
                    best = i
            if best is None:
                unmatched += 1
            else:
                prev[best, j] /= ratio
                applied += 1
    return applied, unmatched


def clean_returns(close: np.ndarray, prev: np.ndarray) -> np.ndarray:
    r = close / prev - 1.0
    out: np.ndarray = np.where(np.abs(r) > MAX_DAY_MOVE, 0.0, r)
    return out


def chain_isins(days: Sequence[list[Row] | None], base: Callable[[Row], str]) -> dict[str, str]:
    """New ISIN -> the ISIN it replaces, when one stops trading and the other starts on the next day under the
    same symbol, as happens when a company changes its share's face value."""
    first: dict[str, tuple[int, str]] = {}
    last: dict[str, tuple[int, str]] = {}
    for i, rows in enumerate(days):
        for r in rows or []:
            k = base(r)
            first.setdefault(k, (i, r.symbol))
            last[k] = (i, r.symbol)
    have = [i for i, rows in enumerate(days) if rows is not None]
    before = {have[n + 1]: have[n] for n in range(len(have) - 1)}
    ending = {(d, sym): k for k, (d, sym) in last.items()}
    parent = {}
    for k, (f, sym) in first.items():
        a = ending.get((before.get(f, -1), sym))
        if a is not None and a != k:
            parent[k] = a
    return parent


def assemble(
    dates: np.ndarray,
    days: Sequence[list[Row] | None],
    mtos: Sequence[dict[tuple[str, str], float] | None],
    nifty: Mkt,
    splits: dict[str, list[tuple[int, float]]] | None = None,
) -> Panel:
    link: dict[str, str] = {}  # symbol -> its ISIN on the first day the files carry one
    for rows in days:
        for r in rows or []:
            if r.isin:
                link.setdefault(r.symbol, r.isin)

    def base(r: Row) -> str:
        return r.isin or link.get(r.symbol, "SYM:" + r.symbol)

    parent = chain_isins(days, base)

    def root(k: str) -> str:
        while k in parent:
            k = parent[k]
        return k

    def key(r: Row) -> str:
        return root(base(r))

    isins = sorted({key(r) for rows in days if rows for r in rows})
    col = {s: j for j, s in enumerate(isins)}
    n, m = len(dates), len(isins)
    close = np.full((n, m), np.nan, np.float64)
    prev = np.full((n, m), np.nan, np.float64)
    value = np.zeros((n, m), np.float32)
    eq = np.zeros((n, m), bool)
    deliv = np.full((n, m), np.nan, np.float32)
    have = np.array([rows is not None for rows in days])
    symbol = [""] * m
    for i, rows in enumerate(days):
        mto = mtos[i]
        for r in rows or []:
            j = col[key(r)]
            close[i, j], prev[i, j], value[i, j], eq[i, j] = r.close, r.prev, r.value, r.series == "EQ"
            symbol[j] = r.symbol
            if mto is not None and (r.symbol, r.series) in mto:
                deliv[i, j] = mto[(r.symbol, r.series)]
    events: dict[str, set[tuple[int, float]]] = {}
    for k, ev in (splits or {}).items():
        events.setdefault(root(k), set()).update(ev)
    applied, unmatched = apply_splits(dates, close, prev, col, {k: sorted(v) for k, v in events.items()})
    with np.errstate(invalid="ignore"):
        big_at = np.argwhere(np.abs(close / prev - 1.0) > MAX_DAY_MOVE)
    ret = clean_returns(close, prev).astype(np.float32)
    pos = np.searchsorted(nifty.dates, dates)
    if not np.array_equal(nifty.dates[pos], dates):
        raise ValueError("share price days must be Nifty trading days")
    exp = np.array([int(np.searchsorted(pos, e)) for e in nifty.expiry if pos[0] <= e <= pos[-1]], dtype=np.int64)
    return Panel(
        dates,
        isins,
        close,
        ret,
        value,
        eq,
        deliv,
        have,
        np.nan_to_num(market(nifty)[pos]),
        np.nan_to_num(nifty.rc[pos]),
        exp,
        big_moves=len(big_at),
        big_at=big_at,
        symbol=symbol,
        splits_applied=applied,
        splits_unmatched=unmatched,
    )


def calendar(nifty: Mkt) -> np.ndarray:
    d = nifty.dates
    out: np.ndarray = d[(d >= FIRST_DAY) & (d <= LAST_DAY5)]
    return out


def load(data_dir: Path = DATA8) -> Panel:
    nifty = build("nifty")
    cache = data_dir / "panel.npz"
    if cache.exists():
        z = np.load(cache, allow_pickle=False)
        return Panel(
            z["dates"],
            [str(s) for s in z["isin"]],
            z["close"],
            z["ret"],
            z["value"],
            z["eq"],
            z["deliv"],
            z["have"],
            z["mkt"],
            z["nifty_rc"],
            z["expiry"],
            big_moves=int(z["big_moves"]),
            big_at=z["big_at"],
            symbol=[str(x) for x in z["symbol"]],
            splits_applied=int(z["splits_applied"]),
            splits_unmatched=int(z["splits_unmatched"]),
        )
    dates = calendar(nifty)
    p = assemble(
        dates,
        [read_cm(int(d), data_dir) for d in dates],
        [read_mto(int(d), data_dir) for d in dates],
        nifty,
        read_splits(data_dir),
    )
    np.savez(
        cache,
        dates=p.dates,
        isin=np.array(p.isin),
        close=p.close,
        ret=p.ret,
        value=p.value,
        eq=p.eq,
        deliv=p.deliv,
        have=p.have,
        mkt=p.mkt,
        nifty_rc=p.nifty_rc,
        expiry=p.expiry,
        big_moves=np.array(p.big_moves),
        big_at=p.big_at,
        symbol=np.array(p.symbol),
        splits_applied=np.array(p.splits_applied),
        splits_unmatched=np.array(p.splits_unmatched),
    )
    return p


# ------------------------------------------------------------------ signals


def month_ends(p: Panel) -> np.ndarray:
    """Index of each month's last day with a share price file."""
    idx = np.flatnonzero(p.have)
    ym = p.dates[idx] // 100
    out: np.ndarray = idx[np.r_[ym[1:] != ym[:-1], True]]
    return out


@dataclass
class Signals:
    me: np.ndarray  # month-end indices
    index: np.ndarray  # (day, stock) adjusted price index, 1 at the start
    nprice: np.ndarray  # (day + 1, stock) cumulative count of days with a close
    elig: dict[int, np.ndarray]  # month end -> eligible stock indices
    shares: np.ndarray = field(default_factory=lambda: np.zeros(0, bool))  # company shares, not ETFs or funds


def is_share(key: str) -> bool:
    """Indian company shares have ISINs starting INE; funds and ETFs (INF) trade in the EQ series too."""
    return key.startswith(("INE", "SYM:"))


def signals(p: Panel) -> Signals:
    index = np.cumprod(1.0 + np.nan_to_num(p.ret.astype(np.float64)), axis=0)
    nprice = np.vstack([np.zeros((1, len(p.isin)), np.int32), np.cumsum(np.isfinite(p.close), axis=0, dtype=np.int32)])
    s = Signals(month_ends(p), index, nprice, {}, np.array([is_share(k) for k in p.isin], bool))
    for t in s.me:
        s.elig[int(t)] = eligible(p, s, int(t))
    return s


def count(s: Signals, t: int, days: int) -> np.ndarray:
    """Days with a close among the `days` trading days ending at t."""
    out: np.ndarray = s.nprice[t + 1] - s.nprice[max(t + 1 - days, 0)]
    return out


def eligible(p: Panel, s: Signals, t: int) -> np.ndarray:
    if t + 1 < HISTORY:
        return np.zeros(0, np.int64)
    ok = p.eq[t] & s.shares & (count(s, t, HISTORY) >= MIN_HISTORY)
    cand = np.flatnonzero(ok)
    if len(cand) == 0:
        return cand
    med = np.median(p.value[t + 1 - VALUE_DAYS : t + 1, cand], axis=0)
    order = np.lexsort((cand, -med))
    out: np.ndarray = np.sort(cand[order[:UNIVERSE]])
    return out


def window(x: np.ndarray, t: int, days: int) -> np.ndarray:
    out: np.ndarray = x[max(t + 1 - days, 0) : t + 1]
    return out


Score = Callable[[Panel, Signals, int, Point], np.ndarray]


def momentum(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    k = int(np.searchsorted(s.me, t))
    lb = int(q["lookback"])
    if k < lb:
        return np.full(len(p.isin), np.nan)
    a, b = s.me[k - lb], s.me[k - 1]
    out: np.ndarray = s.index[b] / s.index[a] - 1.0
    return out


def low_vol(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    w = int(q["days"])
    r = window(p.ret, t, w).astype(np.float64)
    ok = np.isfinite(r).sum(axis=0) >= 0.9 * w
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        sd = np.nanstd(r, axis=0, ddof=1)
    out: np.ndarray = np.where(ok, -sd, np.nan)
    return out


def delivery(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    short, long_ = window(p.deliv, t, 20).astype(np.float64), window(p.deliv, t, HISTORY).astype(np.float64)
    ok = (np.isfinite(short).sum(axis=0) >= 15) & (np.isfinite(long_).sum(axis=0) >= 200)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        rise = np.nanmean(short, axis=0) - np.nanmean(long_, axis=0)
    sign = 1.0 if q["side"] == "rise" else -1.0
    out: np.ndarray = np.where(ok, sign * rise, np.nan)
    return out


def losers(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    k = int(np.searchsorted(s.me, t))
    if k < 1:
        return np.full(len(p.isin), np.nan)
    out: np.ndarray = -(s.index[t] / s.index[s.me[k - 1]] - 1.0)
    return out


def near_high(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    out: np.ndarray = s.index[t] / window(s.index, t, HISTORY).max(axis=0)
    return out


def price_level(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    c = p.close[t].astype(np.float64)
    out: np.ndarray = -c if q["side"] == "lowest" else c
    return out


def grid(**axes: tuple[object, ...]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


@dataclass
class Idea8:
    score: Score
    grid: list[Point]


IDEAS8: dict[str, Idea8] = {
    "momentum": Idea8(momentum, grid(lookback=(6, 12), n=(20, 40))),
    "low_vol": Idea8(low_vol, grid(days=(60, 250), n=(20, 40))),
    "delivery": Idea8(delivery, grid(side=("rise", "fall"), n=(20, 40))),
    "losers": Idea8(losers, grid(n=(20, 40))),
    "near_high": Idea8(near_high, grid(n=(20, 40))),
    "price_level": Idea8(price_level, grid(side=("lowest", "highest"), n=(20, 40))),
}


def pick(score: np.ndarray, elig: np.ndarray, n: int) -> np.ndarray:
    """The n eligible stocks with the highest finite score, ties to the earlier ISIN."""
    sc = score[elig]
    ok = np.isfinite(sc)
    cand, sc = elig[ok], sc[ok]
    order = np.lexsort((cand, -sc))
    out: np.ndarray = np.sort(cand[order[:n]])
    return out


def picks(p: Panel, s: Signals, idea: Idea8, q: Point) -> dict[int, np.ndarray]:
    out = {}
    for t in s.me:
        el = s.elig[int(t)]
        if len(el):
            out[int(t)] = pick(idea.score(p, s, int(t), q), el, int(q["n"]))
    return out


# ------------------------------------------------------------------ the book


@dataclass
class Book:
    ret: np.ndarray  # daily net return on capital, NaN before the first trade and on days with no file
    held: float  # mean number of stocks held
    turnover: float  # one-way share of capital traded a year, shares only
    delisted: int


def book8(p: Panel, chosen: dict[int, np.ndarray]) -> Book:
    """Equal weights at each rebalance, drifting between, against a short in Nifty futures of the same value."""
    n = len(p.dates)
    have = np.flatnonzero(p.have)
    nxt = {int(have[k]): int(have[k + 1]) for k in range(len(have) - 1)}
    trade = {nxt[t]: sel for t, sel in chosen.items() if t in nxt}
    buy, sell = stock_costs(p.cost_scale)
    fbuy, fsell = side_costs("nifty", p.cost_scale)
    expiry = set(p.expiry.tolist())
    out = np.full(n, np.nan)
    pos: dict[int, float] = {}
    miss: dict[int, int] = {}
    hedge, started, traded, delisted, held, days = 0.0, False, 0.0, 0, 0, 0
    for i in range(n):
        if not p.have[i]:
            continue
        if started:
            gross, cost, growth = 0.0, 0.0, {}
            for j, v in list(pos.items()):
                r, gone = float(p.ret[i, j]), False
                if np.isfinite(r):
                    miss[j] = 0
                else:
                    miss[j] = miss.get(j, 0) + 1
                    r = 0.0
                    if miss[j] > MAX_FILL and p.last_traded[j] < i:
                        r, gone = -DELIST_LOSS, True
                        delisted += 1
                gross += v * r
                growth[j] = v * (1.0 + r)
                if gone:
                    del pos[j]
                    growth.pop(j)
            # The long side is paid for in cash, so it is hedged against spot Nifty: stocks less Nifty is an
            # excess return. Hedging against futures' excess return (spot less carry) would count carry as gain.
            gross -= hedge * float(p.nifty_rc[i])
            if i in expiry:
                cost += (fbuy + fsell) * hedge
            out[i] = gross - cost
            nav = 1.0 + out[i]
            pos = {j: g / nav for j, g in growth.items() if j in pos}
            hedge = hedge * (1.0 + float(p.nifty_rc[i])) / nav
            held += len(pos)
            days += 1
        if i in trade:
            sel = trade[i]
            target = {int(j): 1.0 / len(sel) for j in sel}
            cost = 0.0
            for j in set(pos) | set(target):
                d = target.get(j, 0.0) - pos.get(j, 0.0)
                cost += buy * max(d, 0.0) + sell * max(-d, 0.0)
                traded += abs(d) / 2.0
            dh = 1.0 - hedge  # a larger hedge is a larger futures sale
            cost += fsell * max(dh, 0.0) + fbuy * max(-dh, 0.0)
            out[i] = (out[i] if started else 0.0) - cost
            pos, hedge, started = target, 1.0, True
            miss = {j: 0 for j in pos}
    years = days / 250.0 if days else 1.0
    return Book(out, held / days if days else 0.0, traded / years, delisted)


# ------------------------------------------------------------------ fit and test


def beyond8(
    p: Panel, r: np.ndarray, lo: int, hi: int, beta: float | None = None
) -> tuple[np.ndarray, np.ndarray, float]:
    months, x = monthly(p.dates, r, lo, hi)
    _, mk = monthly(p.dates, np.where(np.isfinite(r), p.mkt, np.nan), lo, hi)
    out, b = excess_over_market(months, x, mk, beta)
    return months, out, b


def passes8(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA8)


def fit8(name: str, p: Panel, s: Signals) -> dict[str, Any]:
    idea = IDEAS8[name]
    rows = []
    for q in idea.grid:
        bk = book8(p, picks(p, s, idea, q))
        months, x, b = beyond8(p, bk.ret, *FIT8)
        st = summarise(months, x)
        rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {
        "idea": name,
        "fit": list(FIT8),
        "grid_points": len(rows),
        "qualifying": len(good),
        "frozen": frozen,
        "grid": rows,
    }


def test8(name: str, rule: dict[str, Any], p: Panel, s: Signals) -> dict[str, Any]:
    idea = IDEAS8[name]
    q = {k: rule[k] for k in rule["params"]}
    chosen = picks(p, s, idea, q)
    hi = int(p.dates[-1])

    def run(panel: Panel, lo: int = TEST_START8, top: int = hi) -> tuple[dict[str, Any], Book]:
        bk = book8(panel, chosen)
        months, x, _ = beyond8(panel, bk.ret, lo, top, rule["beta"])
        st = {**summarise(months, x), "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]}
        return st, bk

    main, bk = run(p)
    _, raw = monthly(p.dates, bk.ret, TEST_START8, hi)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(p, cost_scale=2.0))[0],
        "2017_2021": run(p, TEST_START8, 20211231)[0],
        "2022_on": run(p, 20220101, hi)[0],
    }
    return {
        "idea": name,
        "rule": q,
        "beta": rule["beta"],
        "test": [TEST_START8, hi],
        **main,
        "raw_ann_return": float(raw.mean() * 12) if len(raw) else None,
        "held": bk.held,
        "turnover": bk.turnover,
        "delisted": bk.delisted,
        "bar": ALPHA8,
        "passes": passes8(main),
        "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()},
    }


def universe_days(p: Panel, s: Signals) -> np.ndarray:
    """(day, stock) True where the stock was eligible at the previous month end, so a rule could hold it."""
    out = np.zeros(p.close.shape, bool)
    ends = [*s.me.tolist(), len(p.dates) - 1]
    for k, t in enumerate(s.me):
        el = s.elig[int(t)]
        if len(el):
            out[int(t) + 1 : ends[k + 1] + 1, el] = True
    return out


def check(p: Panel, s: Signals) -> dict[str, Any]:
    """Data checks run before the fit; no rule is run."""
    stock_days = int(np.isfinite(p.close).sum())
    univ = universe_days(p, s) & np.isfinite(p.close)
    big_univ = int(univ[p.big_at[:, 0], p.big_at[:, 1]].sum()) if len(p.big_at) else 0
    share = big_univ / max(int(univ.sum()), 1)
    return {
        "days": len(p.dates),
        "days_without_share_file": int((~p.have).sum()),
        "days_without_delivery_file": int((~np.isfinite(p.deliv).any(axis=1)).sum()),
        "stocks": len(p.isin),
        "stock_days": stock_days,
        "splits_applied": p.splits_applied,
        "splits_unmatched": p.splits_unmatched,
        "adjusted_moves_over_40pct_all_stocks": p.big_moves,
        "share_all_stocks": p.big_moves / stock_days if stock_days else None,
        "universe_stock_days": int(univ.sum()),
        "adjusted_moves_over_40pct_in_universe": big_univ,
        "share_in_universe": share,
        "plan_limit": 0.0001,
        "passes_plan_check": bool(share < 0.0001),
    }


def ever_eligible(s: Signals) -> np.ndarray:
    out: np.ndarray = np.unique(np.concatenate([e for e in s.elig.values() if len(e)] or [np.zeros(0, np.int64)]))
    return out


def download_splits(p: Panel, s: Signals, data_dir: Path = DATA8) -> None:
    """Yahoo's split and bonus events for every stock ever in the universe, by its latest NSE symbol."""
    import urllib.error
    import urllib.parse
    import urllib.request

    (data_dir / "splits").mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    missing = []
    for j in ever_eligible(s):
        isin, sym = p.isin[int(j)], p.symbol[int(j)]
        path = data_dir / "splits" / f"{isin}.json"
        if path.exists():
            continue
        url = SPLIT_URL.format(t=urllib.parse.quote(sym + ".NS"), now=now)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                path.write_bytes(resp.read())
        except (urllib.error.URLError, TimeoutError):
            missing.append(f"{isin} {sym}")
        time.sleep(0.3)
    files = sorted((data_dir / "splits").glob("*.json"))
    md5 = {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in files}  # noqa: S324
    save(OUT8 / "splits_md5.json", {"files": md5, "missing": missing})
    print("split files", len(md5), "missing", len(missing))


def download(nifty: Mkt, data_dir: Path = DATA8) -> None:
    import urllib.error
    import urllib.request

    (data_dir / "cm").mkdir(parents=True, exist_ok=True)
    (data_dir / "mto").mkdir(parents=True, exist_ok=True)

    def get(url: str) -> bytes | None:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})  # noqa: S310
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                    body: bytes = resp.read()
                    return body
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
            except (urllib.error.URLError, TimeoutError):
                pass
            time.sleep(2.0 * (attempt + 1))
        return None

    missing_cm, missing_mto = [], []
    for d in calendar(nifty):
        d = int(d)
        cm = data_dir / "cm" / f"{d}.zip"
        if not cm.exists():
            for url in cm_urls(d):
                body = get(url)
                if body is not None and body[:2] == b"PK":
                    cm.write_bytes(body)
                    break
            else:
                missing_cm.append(d)
            time.sleep(0.15)
        mto = data_dir / "mto" / f"{d}.DAT"
        if not mto.exists():
            body = get(mto_url(d))
            if body is not None and b"\n20," in body:
                mto.write_bytes(body)
            else:
                missing_mto.append(d)
            time.sleep(0.15)
    files = sorted((data_dir / "cm").glob("*.zip")) + sorted((data_dir / "mto").glob("*.DAT"))
    md5 = {f"{f.parent.name}/{f.name}": hashlib.md5(f.read_bytes()).hexdigest() for f in files}  # noqa: S324
    save(
        OUT8 / "source_md5.json",
        {"files": md5, "missing_share_files": missing_cm, "missing_delivery_files": missing_mto},
    )
    print("files", len(md5), "missing share files", len(missing_cm), "missing delivery files", len(missing_mto))


def main(stage: str) -> None:
    if stage == "download":
        download(build("nifty"))
        return
    p = load()
    s = signals(p)
    if stage == "splits":
        download_splits(p, s)
        (DATA8 / "panel.npz").unlink(missing_ok=True)  # rebuild with the splits applied
        return
    if stage == "check":
        out = check(p, s)
        save(OUT8 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if stage == "fit":
        for name in IDEAS8:
            out = fit8(name, p, s)
            save(OUT8 / f"{name}_fit.json", out)
            fz = out["frozen"]
            print(
                name,
                "qualifying",
                out["qualifying"],
                "of",
                out["grid_points"],
                "frozen",
                fz and {k: fz[k] for k in IDEAS8[name].grid[0]},
            )
        return
    if stage == "freeze":
        frozen = {}
        for name, idea in IDEAS8.items():
            fz = json.loads((OUT8 / f"{name}_fit.json").read_text())["frozen"]
            if fz is not None:
                params = list(idea.grid[0])
                frozen[name] = {
                    **{k: fz[k] for k in params},
                    "params": params,
                    "beta": fz["beta"],
                    "fit_sharpe": fz["sharpe"],
                }
        save(OUT8 / "frozen.json", frozen)
        print(json.dumps(frozen, indent=1))
        return
    if stage == "test":
        path = OUT8 / "frozen.json"
        if not path.exists():
            raise SystemExit("no frozen rules: commit results/round8/frozen.json before the test")
        for name, rule in json.loads(path.read_text()).items():
            out = test8(name, rule, p, s)
            save(OUT8 / f"{name}_test.json", out)
            keys = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
            print(name, json.dumps({k: out[k] for k in keys}), "passes" if out["passes"] else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fit")
