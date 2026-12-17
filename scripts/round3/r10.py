"""Round 10 (see docs/round10_plan.md): what India's stock futures and options say about the shares.

Every rule buys the N stocks with the highest score and sells the N with the lowest, in stock futures,
from the close of the day after a monthly expiry to the next expiry. Signals use only the expiry day's
file and earlier ones.
Usage: python r10.py parse | check | fit | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, excess_over_market, qualifies, save, summarise
from r5common import BROKERAGE, GST, NSE_TXN, SEBI, STAMP_BUY, STT_SELL, Mkt, build, market
from r7 import _date
from r9 import DATA9, FIRST9, LAST9, file_for

OUT10 = ROOT / "results" / "round10"
CACHE10 = DATA9 / "stocks.pkl"
FIT10 = (201607, 202012)  # expiry months
TEST10 = (202101, 202611)
N_TESTS10 = 62  # 57 tests in rounds 1 to 9 and the fund test, 5 ideas here
ALPHA10 = 0.05 / N_TESTS10

SLIP10 = 0.0005  # stock futures slippage each way
CA_GAP = 0.05  # a future's day move this far from the share's is a corporate-action adjustment
MAX_FUT_MOVE = 0.20  # an unmatched future's day move beyond this is set to zero
MIN_MULT = 4  # an idea needs a signal for at least MIN_MULT * N stocks in a period
MAX_SKIP_FIT = 0.10
MAX_UNMATCHED = 0.05
IV_LO, IV_HI = 0.01, 3.0
NEAR_DAYS = 3
MIN_EXPIRING = 10  # stock futures expiring that day that traded, for a day to count as an expiry

FUT_COLS = ("expiry", "close", "settle", "traded", "oi")
OPT_COLS = ("strike", "call", "close", "traded", "oi")


# ------------------------------------------------------------------ reading NSE files


def _num(s: str) -> float:
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0


def parse10(text: str, day: int) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Stock futures (columns FUT_COLS) and, on an expiry day, the stock options of the next expiry (OPT_COLS)."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}, {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "INSTRUMENT" in keys:
        f = {
            "inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
            "cl": "CLOSE", "st": "SETTLE_PR", "n": "CONTRACTS", "oi": "OPEN_INT", "fut": "FUTSTK", "opt": "OPTSTK",
        }  # fmt: skip
    elif "FinInstrmTp" in keys:
        f = {
            "inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
            "cl": "ClsPric", "st": "SttlmPric", "n": "TtlTradgVol", "oi": "OpnIntrst", "fut": "STF", "opt": "STO",
            "act": "FininstrmActlXpryDt",
        }  # fmt: skip
    else:
        raise ValueError("unknown bhavcopy format")
    futs: dict[str, list[list[float]]] = {}
    opts: list[tuple[str, int, list[float]]] = []
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        inst = g.get(f["inst"], "")
        if inst not in (f["fut"], f["opt"]):
            continue
        exp_s = g.get(f.get("act", ""), "") or g[f["exp"]]
        exp = _date(exp_s)
        if exp < day:
            continue
        sym = g[f["sym"]]
        if inst == f["fut"]:
            futs.setdefault(sym, []).append(
                [float(exp), _num(g[f["cl"]]), _num(g[f["st"]]), _num(g[f["n"]]), _num(g[f["oi"]])]
            )
        elif g[f["typ"]] in ("CE", "PE"):
            opts.append(
                (sym, exp, [_num(g[f["k"]]), float(g[f["typ"]] == "CE"), _num(g[f["cl"]]), _num(g[f["n"]]),
                            _num(g[f["oi"]])])
            )  # fmt: skip
    fut = {s: np.array(sorted(v), dtype=np.float64) for s, v in futs.items()}
    expiring = sum(1 for v in fut.values() if any(int(x[0]) == day and x[3] > 0 for x in v))
    opt: dict[str, np.ndarray] = {}
    if expiring >= MIN_EXPIRING:
        nxt = {s: next_expiry(v, day) for s, v in fut.items()}
        grouped: dict[str, list[list[float]]] = {}
        for sym, exp, row in opts:
            e = nxt.get(sym)
            if e is not None and exp == e:
                grouped.setdefault(sym, []).append(row)
        opt = {s: np.array(v, dtype=np.float64) for s, v in grouped.items()}
    return fut, opt


def read10(path: Path, day: int) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return parse10(z.read(name).decode("utf-8", "replace"), day)


# ------------------------------------------------------------------ contracts


def next_expiry(fut: np.ndarray, day: int) -> int | None:
    """The earliest expiry after day among a stock's futures."""
    later = fut[fut[:, 0] > day, 0] if len(fut) else np.zeros(0)
    return int(later.min()) if len(later) else None


def contract(fut: np.ndarray | None, expiry: int) -> np.ndarray | None:
    """The row of the future expiring nearest the given date, within NEAR_DAYS calendar days."""
    if fut is None or not len(fut):
        return None
    gap = np.abs(_days(fut[:, 0]) - _days(np.array([float(expiry)]))[0])
    k = int(np.argmin(gap))
    return fut[k] if gap[k] <= NEAR_DAYS else None


def _days(d: np.ndarray) -> np.ndarray:
    """yyyymmdd floats to day numbers."""
    out = [np.datetime64(f"{int(x) // 10000:04d}-{int(x) // 100 % 100:02d}-{int(x) % 100:02d}") for x in d]
    return np.array(out, dtype="datetime64[D]").astype(np.int64)


def price(row: np.ndarray | None) -> float:
    """A future's close if it traded, else its settlement price; NaN if neither."""
    if row is None:
        return math.nan
    p = row[1] if row[3] > 0 and row[1] > 0 else row[2]
    return float(p) if p > 0 else math.nan


# ------------------------------------------------------------------ the data


@dataclass
class Ctx10:
    days: np.ndarray  # yyyymmdd of each day with a file
    fut: list[dict[str, np.ndarray]]  # each day's stock futures
    opt: dict[int, dict[str, np.ndarray]]  # day index -> next-expiry stock options, on expiry days
    cash: dict[str, np.ndarray]  # symbol -> share return over each day's span, NaN if none
    mkt: np.ndarray  # Nifty futures' excess return over each day's span
    cost_scale: float = 1.0
    expiries: list[int] = field(default_factory=list)  # day indices of expiry days
    ivs: dict[tuple[int, str], dict[tuple[float, bool], float]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.expiries:
            self.expiries = expiry_days(self.days, self.fut)


def expiry_days(days: np.ndarray, fut: list[dict[str, np.ndarray]]) -> list[int]:
    """Indices of days on which at least MIN_EXPIRING stock futures expiring that day traded."""
    out = []
    for i, d in enumerate(days.tolist()):
        n = sum(1 for v in fut[i].values() if bool(((v[:, 0] == d) & (v[:, 3] > 0)).any()))
        if n >= MIN_EXPIRING:
            out.append(i)
    return out


@dataclass(frozen=True)
class Period10:
    signal: int  # day index of the expiry day the signal uses
    entry: int  # day index of the next day, bought or sold at its close
    exit: int  # day index of the next expiry, closed at its close
    expiry: int  # yyyymmdd of the next expiry
    month: int  # yyyymm of the next expiry


def periods10(c: Ctx10) -> list[Period10]:
    out = []
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        if a + 1 < b:
            e = int(c.days[b])
            out.append(Period10(a, a + 1, b, e, e // 100))
    return out


@dataclass
class Moves:
    """Per period, each held stock's gross return over the period, and the corporate-action counts."""

    ret: dict[int, dict[str, float]]  # period month -> symbol -> return
    position_days: int = 0
    unmatched_days: int = 0
    replaced: int = 0
    zeroed: int = 0
    missing: int = 0


def stock_moves(c: Ctx10, ps: list[Period10]) -> Moves:
    out = Moves({})
    for p in ps:
        rets: dict[str, float] = {}
        for sym, fut in c.fut[p.signal].items():
            # the universe: the period contract has a price on the signal day and on the entry day
            if not math.isfinite(price(contract(fut, p.expiry))):
                continue
            prev = price(contract(c.fut[p.entry].get(sym), p.expiry))
            if not math.isfinite(prev):
                continue
            cash = c.cash.get(sym)
            growth = 1.0
            for i in range(p.entry + 1, p.exit + 1):
                now = price(contract(c.fut[i].get(sym), p.expiry))
                out.position_days += 1
                if not math.isfinite(now):
                    out.missing += 1
                    continue
                r = now / prev - 1.0
                prev = now
                cr = float(cash[i]) if cash is not None else math.nan
                if math.isfinite(cr):
                    if abs(r - cr) > CA_GAP:
                        r = cr
                        out.replaced += 1
                else:
                    out.unmatched_days += 1
                    if abs(r) > MAX_FUT_MOVE:
                        r = 0.0
                        out.zeroed += 1
                growth *= 1.0 + r
            rets[sym] = growth - 1.0
        out.ret[p.month] = rets
    return out


def market_by_period(c: Ctx10, ps: list[Period10]) -> dict[int, float]:
    return {p.month: float(np.prod(1.0 + c.mkt[p.entry + 1 : p.exit + 1]) - 1.0) for p in ps}


# ------------------------------------------------------------------ option-implied volatility


def b76_one(f: float, k: float, sig: float, t: float, call: bool) -> float:
    if sig <= 0 or t <= 0:
        return max(f - k, 0.0) if call else max(k - f, 0.0)
    d1 = (math.log(f / k) + 0.5 * sig * sig * t) / (sig * math.sqrt(t))
    d2 = d1 - sig * math.sqrt(t)
    n = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0)))
    n2 = 0.5 * (1.0 + math.erf(d2 / math.sqrt(2.0)))
    c = f * n - k * n2
    return c if call else c - f + k


def iv_one(px: float, f: float, k: float, t: float, call: bool) -> float:
    """Black-76 implied volatility; NaN if the price is not above intrinsic or the volatility is outside 1% to 300%."""
    intrinsic = max(f - k, 0.0) if call else max(k - f, 0.0)
    if not (px > intrinsic and f > 0 and k > 0 and t > 0):
        return math.nan
    lo, hi = 1e-4, 5.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if b76_one(f, k, mid, t, call) > px:
            hi = mid
        else:
            lo = mid
    v = 0.5 * (lo + hi)
    return v if IV_LO <= v <= IV_HI else math.nan


def valid_ivs(opts: np.ndarray, f: float, t: float) -> dict[tuple[float, bool], float]:
    """(strike, is call) -> implied volatility for options with strikes 80% to 110% of f that traded."""
    out = {}
    for k, call, close, traded, _ in opts:
        if traded > 0 and 0.8 <= k / f <= 1.1:
            v = iv_one(float(close), f, float(k), t, bool(call))
            if math.isfinite(v):
                out[(float(k), bool(call))] = v
    return out


# ------------------------------------------------------------------ signals


@dataclass(frozen=True)
class Here:
    """What a signal may look at: the signal day's index and the period contract's expiry."""

    c: Ctx10
    t: int
    expiry: int


def _setup(h: Here, sym: str) -> tuple[float, float] | None:
    row = contract(h.c.fut[h.t].get(sym), h.expiry)
    f = price(row)
    if not math.isfinite(f):
        return None
    days = float(_days(np.array([float(h.expiry)]))[0] - _days(np.array([float(h.c.days[h.t])]))[0])
    return f, days / 365.0


def _ivs(h: Here, sym: str) -> tuple[float, dict[tuple[float, bool], float]] | None:
    s, opts = _setup(h, sym), h.c.opt.get(h.t, {}).get(sym)
    if s is None or opts is None:
        return None
    key = (h.t, sym)
    if key not in h.c.ivs:
        h.c.ivs[key] = valid_ivs(opts, *s)
    return s[0], h.c.ivs[key]


def iv_spread(h: Here, sym: str, q: Point) -> float:
    s = _ivs(h, sym)
    if s is None:
        return math.nan
    f, iv = s
    diffs = [iv[(k, True)] - iv[(k, False)] for (k, call) in iv if call and (k, False) in iv and 0.9 <= k / f <= 1.1]
    return float(np.mean(diffs)) if diffs else math.nan


def _nearest(iv: dict[tuple[float, bool], float], f: float, call: bool, lo: float, hi: float, target: float) -> float:
    ks = sorted(k for (k, c) in iv if c == call and lo <= k / f <= hi)
    if not ks:
        return math.nan
    k = min(ks, key=lambda x: (abs(x / f - target), x))
    return iv[(k, call)]


def skew(h: Here, sym: str, q: Point) -> float:
    s = _ivs(h, sym)
    if s is None:
        return math.nan
    f, iv = s
    return -(_nearest(iv, f, False, 0.80, 0.95, 0.95) - _nearest(iv, f, True, 0.95, 1.05, 1.0))  # long low skew


def oi_buildup(h: Here, sym: str, q: Point) -> float:
    w = int(q["days"])
    if h.t - w < 0:
        return math.nan
    now, then = h.c.fut[h.t].get(sym), h.c.fut[h.t - w].get(sym)
    if now is None or then is None:
        return math.nan
    oi_now, oi_then = float(now[:, 4].sum()), float(then[:, 4].sum())
    if not (oi_then > 0 and oi_now > oi_then):
        return math.nan
    a, b = price(contract(now, h.expiry)), price(contract(then, h.expiry))
    return a / b - 1.0 if math.isfinite(a) and math.isfinite(b) else math.nan


def calendar_spread(h: Here, sym: str, q: Point) -> float:
    fut = h.c.fut[h.t].get(sym)
    near = contract(fut, h.expiry)
    if fut is None or near is None or near[2] <= 0:
        return math.nan
    later = fut[fut[:, 0] > near[0]]
    if not len(later) or later[0, 2] <= 0:
        return math.nan
    gap = float(_days(later[:1, 0])[0] - _days(near[:1])[0])
    x = math.log(later[0, 2] / near[2]) * 365.0 / gap
    return x if q["side"] == "high" else -x


def pcr(h: Here, sym: str, q: Point) -> float:
    opts = h.c.opt.get(h.t, {}).get(sym)
    if opts is None:
        return math.nan
    calls, puts = float(opts[opts[:, 1] == 1, 4].sum()), float(opts[opts[:, 1] == 0, 4].sum())
    if not (calls > 0 and puts > 0):
        return math.nan
    return puts / calls if q["side"] == "high" else -puts / calls


Score = Callable[[Here, str, Point], float]


def grid(**axes: tuple[object, ...]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


@dataclass
class Idea10:
    score: Score
    grid: list[Point]
    # the parts of a grid point the score depends on, so scores are computed once for every N
    keys: tuple[str, ...] = ()


IDEAS10: dict[str, Idea10] = {
    "iv_spread": Idea10(iv_spread, grid(n=(10, 20))),
    "skew": Idea10(skew, grid(n=(10, 20))),
    "oi_buildup": Idea10(oi_buildup, grid(days=(5, 20), n=(10, 20)), ("days",)),
    "calendar": Idea10(calendar_spread, grid(side=("high", "low"), n=(10, 20)), ("side",)),
    "pcr": Idea10(pcr, grid(side=("high", "low"), n=(10, 20)), ("side",)),
}


def scores(c: Ctx10, p: Period10, idea: Idea10, q: Point) -> dict[str, float]:
    h = Here(c, p.signal, p.expiry)
    out = {}
    for sym in sorted(c.fut[p.signal]):
        v = idea.score(h, sym, q)
        if math.isfinite(v):
            out[sym] = v
    return out


def long_short10(sc: dict[str, float], held: dict[str, float], n: int) -> tuple[list[str], list[str]] | None:
    """The n highest and n lowest scores among stocks that could be held; None if fewer than MIN_MULT * n."""
    cand = [(v, s) for s, v in sc.items() if s in held]
    if len(cand) < MIN_MULT * n:
        return None
    cand.sort(key=lambda x: (-x[0], x[1]))
    return [s for _, s in cand[:n]], [s for _, s in cand[-n:]]


# ------------------------------------------------------------------ the book


def side_cost10(scale: float = 1.0) -> float:
    """Cost of a buy plus a sale, per rupee of one position."""
    fees = (NSE_TXN + SEBI + BROKERAGE) * (1 + GST)
    return scale * (STAMP_BUY + STT_SELL + 2 * fees + 2 * SLIP10)


@dataclass
class Run10:
    months: np.ndarray
    net: np.ndarray  # long less short, less costs
    long: np.ndarray  # long side less its costs
    short: np.ndarray  # short side (the fall of the shorted stocks) less its costs
    mkt: np.ndarray
    skipped: int


def run10(
    c: Ctx10, ps: list[Period10], moves: Moves, idea: Idea10, q: Point, cache: dict[Any, Any] | None = None
) -> Run10:
    cost = side_cost10(c.cost_scale)
    mk = market_by_period(c, ps)
    rows, skipped = [], 0
    sq = {k: q[k] for k in idea.keys}
    for p in ps:
        key = (id(idea), tuple(sorted(sq.items())), p.month)
        sc = cache.get(key) if cache is not None else None
        if sc is None:
            sc = scores(c, p, idea, q)
            if cache is not None:
                cache[key] = sc
        held = moves.ret.get(p.month, {})
        pick = long_short10(sc, held, int(q["n"]))
        if pick is None:
            skipped += 1
            rows.append((p.month, 0.0, 0.0, 0.0, mk[p.month]))
            continue
        lg = float(np.mean([held[s] for s in pick[0]])) - cost
        sh = -float(np.mean([held[s] for s in pick[1]])) - cost
        rows.append((p.month, lg + sh, lg, sh, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 5)
    return Run10(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], skipped)


def window(r: Run10, lo: int, hi: int) -> Run10:
    k = (r.months >= lo) & (r.months <= hi)
    return Run10(r.months[k], r.net[k], r.long[k], r.short[k], r.mkt[k], r.skipped)


def passes10(s: dict[str, Any], alpha: float = ALPHA10) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < alpha)


def fit10(
    name: str, c: Ctx10, ps: list[Period10], moves: Moves, cache: dict[Any, Any], ideas: dict[str, Idea10] | None = None
) -> dict[str, Any]:
    idea = (ideas or IDEAS10)[name]
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    rows = []
    for q in idea.grid:
        r = run10(c, fit_ps, moves, idea, q, cache)
        x, b = excess_over_market(r.months, r.net, r.mkt)
        st = summarise(r.months, x)
        share = r.skipped / max(len(fit_ps), 1)
        ok = qualifies(st) and share <= MAX_SKIP_FIT
        rows.append({**q, **st, "beta": b, "skipped": r.skipped, "skipped_share": share, "qualifies": ok})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": name, "fit": list(FIT10), "grid_points": len(rows), "qualifying": len(good), "frozen": frozen,
            "grid": rows}  # fmt: skip


def test10(
    name: str,
    rule: dict[str, Any],
    c: Ctx10,
    ps: list[Period10],
    moves: Moves,
    ideas: dict[str, Idea10],
    alpha: float,
) -> dict[str, Any]:
    idea = ideas[name]
    q = {k: rule[k] for k in rule["params"]}
    test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
    beta = float(rule["beta"])
    cache: dict[Any, Any] = {}

    def stats(r: Run10) -> dict[str, Any]:
        x, _ = excess_over_market(r.months, r.net, r.mkt, beta)
        return summarise(r.months, x)

    r = run10(c, test_ps, moves, idea, q, cache)
    x, _ = excess_over_market(r.months, r.net, r.mkt, beta)
    main = summarise(r.months, x)
    r2 = run10(replace(c, cost_scale=2.0), test_ps, moves, idea, q, cache)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    raw = summarise(r.months, r.net)
    lg = summarise(r.months, r.long - r.mkt)
    sh = summarise(r.months, r.short + r.mkt)
    worst = int(np.argmin(x))
    return {
        "idea": name,
        "rule": q,
        "beta": beta,
        "test": list(TEST10),
        **main,
        "monthly": [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)],
        "worst_period": [int(r.months[worst]), float(x[worst])],
        "skipped": r.skipped,
        "bar": alpha,
        "passes": passes10(main, alpha),
        "checks": {
            "double_costs": {k: stats(r2)[k] for k in keep},
            "2021_2023": {k: stats(window(r, 202101, 202312))[k] for k in keep},
            "2024_on": {k: stats(window(r, 202401, TEST10[1]))[k] for k in keep},
            "raw": {k: raw[k] for k in keep},
            "long_side_vs_market": {k: lg[k] for k in keep},
            "short_side_vs_market": {k: sh[k] for k in keep},
        },
    }


# ------------------------------------------------------------------ loading


def spans(days: np.ndarray, src_dates: np.ndarray, src_ret: np.ndarray) -> np.ndarray:
    """Compound a daily return series over each day's span (previous file day, this day]; NaN if any part is."""
    pos = np.searchsorted(src_dates, days, side="right")  # index after this day
    out = np.full(len(days), np.nan)
    for i in range(1, len(days)):
        a = int(np.searchsorted(src_dates, days[i - 1], side="right"))
        seg = src_ret[a : int(pos[i])]
        if len(seg) and int(src_dates[int(pos[i]) - 1]) == int(days[i]):
            out[i] = float(np.prod(1.0 + seg) - 1.0)
    return out


def by_day_symbol(
    days: np.ndarray, src_dates: np.ndarray, ret: np.ndarray, cols: dict[str, np.ndarray]
) -> dict[str, np.ndarray]:
    """For each symbol, the return over each day's span of the share column that symbol named in that day's share
    file (-1: none); NaN where there is none."""
    span: dict[int, np.ndarray] = {}
    out = {}
    for sym, col in cols.items():
        x = np.full(len(days), np.nan)
        for j in np.unique(col[col >= 0]).tolist():
            if j not in span:
                span[j] = spans(days, src_dates, ret[:, j].astype(np.float64))
            x[col == j] = span[j][col == j]
        out[sym] = x
    return out


def cash_by_symbol(days: np.ndarray, fno: set[str]) -> dict[str, np.ndarray]:
    """Round 8's split-adjusted share returns, matched by the symbol each share carries in that day's share file
    (plan amendment 1), with round 8's own way of following a share across ISIN changes."""
    import r8

    cache = DATA9 / "cash10.pkl"
    if cache.exists():
        out: dict[str, np.ndarray] = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script
        return out
    panel = r8.load()
    cm_days = panel.dates
    rows = [r8.read_cm(int(d)) for d in cm_days.tolist()]
    link: dict[str, str] = {}
    for rs in rows:
        for r in rs or []:
            if r.isin:
                link.setdefault(r.symbol, r.isin)

    def base(r: r8.Row) -> str:
        return r.isin or link.get(r.symbol, "SYM:" + r.symbol)

    parent = r8.chain_isins(rows, base)

    def root(k: str) -> str:
        while k in parent:
            k = parent[k]
        return k

    col = {k: j for j, k in enumerate(panel.isin)}
    pos = {int(d): i for i, d in enumerate(days.tolist())}
    cols = {s: np.full(len(days), -1, np.int64) for s in fno}
    for d, rs in zip(cm_days.tolist(), rows, strict=True):
        i = pos.get(int(d))
        if i is None:
            continue
        for r in rs or []:
            if r.symbol in cols and r.series in r8.SERIES:
                cols[r.symbol][i] = col.get(root(base(r)), -1)
    out = by_day_symbol(days, panel.dates, panel.ret, cols)
    cache.write_bytes(pickle.dumps(out))
    return out


def load10() -> Ctx10:
    nifty: Mkt = build("nifty")
    days = np.array([int(d) for d in nifty.dates if FIRST9 <= d <= LAST9 and file_for(int(d)) is not None])
    if CACHE10.exists():
        fut, opt = pickle.loads(CACHE10.read_bytes())  # noqa: S301 - written by this script from NSE's files
    else:
        fut, opt = [], {}
        for i, d in enumerate(days.tolist()):
            path = file_for(d)
            assert path is not None
            f, o = read10(path, d)
            fut.append(f)
            if o:
                opt[i] = o
            if i % 250 == 0:
                print(f"read {d}", file=sys.stderr)
        CACHE10.write_bytes(pickle.dumps((fut, opt)))
    mkt = spans(days, nifty.dates, np.nan_to_num(market(nifty)))
    fno = {s for day in fut for s in day}
    return Ctx10(days, fut, opt, cash_by_symbol(days, fno), np.nan_to_num(mkt))


# ------------------------------------------------------------------ check, fit, test


def check(c: Ctx10, ps: list[Period10], moves: Moves) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    held = {p.month: len(moves.ret.get(p.month, {})) for p in ps}
    coverage: dict[str, Any] = {}
    ok = True
    for name, idea in IDEAS10.items():
        lows = []
        for q in {tuple((k, q[k]) for k in idea.keys): q for q in idea.grid}.values():
            counts = []
            for p in fit_ps:
                sc = scores(c, p, idea, q)
                counts.append(sum(1 for s in sc if s in moves.ret.get(p.month, {})))
            short = sum(1 for n in counts if n < MIN_MULT * 10) / max(len(counts), 1)
            lows.append({**{k: q[k] for k in idea.keys}, "median_stocks": float(np.median(counts)),
                         "min_stocks": int(min(counts)), "share_below_40": short})  # fmt: skip
            ok &= short <= MAX_SKIP_FIT
        coverage[name] = lows
    unmatched = moves.unmatched_days / max(moves.position_days, 1)
    ok &= unmatched <= MAX_UNMATCHED
    return {
        "days_with_file": len(c.days),
        "expiry_days": len(c.expiries),
        "periods": len(ps),
        "fit_periods": len(fit_ps),
        "test_periods": sum(1 for p in ps if TEST10[0] <= p.month <= TEST10[1]),
        "first_period": ps[0].month if ps else None,
        "last_period": ps[-1].month if ps else None,
        "stocks_held_median": float(np.median(list(held.values()))) if held else 0.0,
        "stocks_held_min": int(min(held.values())) if held else 0,
        "position_days": moves.position_days,
        "unmatched_share": unmatched,
        "corporate_action_days_replaced": moves.replaced,
        "unmatched_moves_zeroed": moves.zeroed,
        "missing_price_days": moves.missing,
        "coverage_at_n10": coverage,
        "passes_plan_check": bool(ok),
    }


def main(stage: str) -> None:
    OUT10.mkdir(parents=True, exist_ok=True)
    c = load10()
    if stage == "parse":
        print(f"{len(c.days)} days, {len(c.expiries)} expiry days")
        return
    ps = periods10(c)
    moves = stock_moves(c, ps)
    if stage == "check":
        out = check(c, ps, moves)
        save(OUT10 / "data_check.json", out)
        print(json.dumps({k: v for k, v in out.items() if k != "coverage_at_n10"}, indent=1))
        print(json.dumps(out["coverage_at_n10"], indent=1))
    elif stage == "fit":
        cache: dict[Any, Any] = {}
        frozen = {}
        for name in IDEAS10:
            res = fit10(name, c, ps, moves, cache)
            save(OUT10 / f"{name}_fit.json", res)
            fz = res["frozen"]
            frozen[name] = None if fz is None else {
                "params": list(IDEAS10[name].grid[0]), **{k: fz[k] for k in IDEAS10[name].grid[0]}, "beta": fz["beta"],
                "sharpe": fz["sharpe"], "t_nw": fz["t_nw"], "ann_return": fz["ann_return"],
            }  # fmt: skip
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen[name])
        save(OUT10 / "frozen.json", frozen)
    elif stage == "test":
        frozen = json.loads((OUT10 / "frozen.json").read_text())
        for name, rule in frozen.items():
            if rule is None:
                continue
            res = test10(name, rule, c, ps, moves, IDEAS10, ALPHA10)
            save(OUT10 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
