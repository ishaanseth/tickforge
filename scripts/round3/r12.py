"""Round 12 (see docs/round12_plan.md): selling delta-hedged option premium on Indian stocks.

Each period sells (or buys) at-the-money straddles on chosen stocks at the close of the day after a monthly
expiry, hedges their delta daily with the stock's future, and closes everything at the close of the day
before the next expiry. Stocks and signals use only the expiry day's file and earlier ones.

Usage: python r12.py parse | check | fit | test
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
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
import r10
from r3common import ROOT, Point, excess_over_market, qualifies, save, summarise
from r5common import BROKERAGE, GST, NSE_TXN, SEBI, STAMP_BUY, STT_SELL
from r7 import NSE_OPT, STAMP_OPT, STT_OPT, _date, b76, implied_vol
from r9 import DATA9, file_for
from r10 import CA_GAP, FIT10, MAX_FUT_MOVE, NEAR_DAYS, SLIP10, TEST10, Ctx10, Here, Period10, contract, price

OUT12 = ROOT / "results" / "round12"
CACHE12 = DATA9 / "opts12.pkl"
N_TESTS12 = 69  # 66 tests in rounds 1 to 11 and the fund test, 3 ideas here
ALPHA12 = 0.05 / N_TESTS12

UNIVERSE = 100  # stocks with the largest option open interest on the signal day
HV_DAYS, HV_MIN = 63, 50
SLIP_OPT, SLIP_OPT_MIN = 0.02, 0.05  # option slippage: share of premium each way, at least Rs 0.05 a share
BROKER_NOTIONAL = BROKERAGE  # Rs 20 an order on Rs 10 lakh of notional
MIN_ENTRY_SHARE, MAX_BAD_PERIODS, MAX_FUTURE_EXITS = 0.80, 0.10, 0.10
MAX_SKIP_FIT = 0.10
MIN_MULT = 4

OPT12 = ("strike", "call", "close", "settle", "traded", "oi")

# ------------------------------------------------------------------ reading


def parse12(text: str, day: int, expiry: int) -> dict[str, np.ndarray]:
    """Stock options whose actual expiry is within NEAR_DAYS of `expiry`, by symbol (columns OPT12)."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "INSTRUMENT" in keys:
        f = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
             "cl": "CLOSE", "st": "SETTLE_PR", "n": "CONTRACTS", "oi": "OPEN_INT", "opt": "OPTSTK"}  # fmt: skip
    elif "FinInstrmTp" in keys:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
             "cl": "ClsPric", "st": "SttlmPric", "n": "TtlTradgVol", "oi": "OpnIntrst", "opt": "STO",
             "act": "FininstrmActlXpryDt"}  # fmt: skip
    else:
        raise ValueError("unknown bhavcopy format")
    target = int(r10._days(np.array([float(expiry)]))[0])
    out: dict[str, list[list[float]]] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f["inst"], "") != f["opt"] or g.get(f["typ"], "") not in ("CE", "PE"):
            continue
        exp = _date(g.get(f.get("act", ""), "") or g[f["exp"]])
        if exp < day or abs(int(r10._days(np.array([float(exp)]))[0]) - target) > NEAR_DAYS:
            continue
        out.setdefault(g[f["sym"]], []).append(
            [r10._num(g[f["k"]]), float(g[f["typ"]] == "CE"), r10._num(g[f["cl"]]), r10._num(g[f["st"]]),
             r10._num(g[f["n"]]), r10._num(g[f["oi"]])]
        )  # fmt: skip
    return {s: np.array(v, dtype=np.float64) for s, v in out.items()}


def read12(path: Path, day: int, expiry: int) -> dict[str, np.ndarray]:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return parse12(z.read(name).decode("utf-8", "replace"), day, expiry)


Book12 = dict[int, dict[str, dict[str, np.ndarray]]]  # period month -> "entry" / "exit" -> symbol -> options


def periods12(c: Ctx10) -> list[Period10]:
    """Round 10's periods, exiting at the close of the day before expiry."""
    return [replace(p, exit=p.exit - 1) for p in r10.periods10(c) if p.exit - 1 > p.entry]


def load_book(c: Ctx10, ps: list[Period10]) -> Book12:
    if CACHE12.exists():
        out: Book12 = pickle.loads(CACHE12.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return out
    book: Book12 = {}
    for p in ps:
        book[p.month] = {}
        for leg, i in (("entry", p.entry), ("exit", p.exit)):
            d = int(c.days[i])
            path = file_for(d)
            book[p.month][leg] = read12(path, d, p.expiry) if path is not None else {}
        print(f"read {p.month}", file=sys.stderr)
    CACHE12.write_bytes(pickle.dumps(book))
    return book


# ------------------------------------------------------------------ one straddle


@dataclass(frozen=True)
class Costs:
    scale: float = 1.0

    def opt(self, prem: float, f0: float, sell: bool) -> float:
        """Charges and slippage per share for one option order."""
        fees = (NSE_OPT * prem + SEBI * prem + BROKER_NOTIONAL * f0) * (1 + GST)
        slip = max(SLIP_OPT * prem, SLIP_OPT_MIN)
        tax = STT_OPT * prem if sell else STAMP_OPT * prem
        return self.scale * (tax + fees + slip)

    def fut(self, notional: float, buy: bool) -> float:
        fees = (NSE_TXN + SEBI + BROKERAGE) * (1 + GST)
        return self.scale * notional * ((STAMP_BUY if buy else STT_SELL) + fees + SLIP10)


@dataclass(frozen=True)
class Trade:
    """A straddle's return per rupee of notional, split into option legs and hedge, and how its exit was valued."""

    ret: float
    legs: float
    hedge: float
    exit_sources: tuple[str, str]


def atm_pair(opts: np.ndarray | None, f: float) -> tuple[np.ndarray, np.ndarray] | None:
    """The call and put at the strike nearest f, both traded with a positive close."""
    if opts is None:
        return None
    ok = opts[(opts[:, 4] > 0) & (opts[:, 2] > 0)]
    calls = {float(r[0]): r for r in ok if r[1] == 1}
    puts = {float(r[0]): r for r in ok if r[1] == 0}
    both = sorted(set(calls) & set(puts), key=lambda k: (abs(k - f), k))
    return (calls[both[0]], puts[both[0]]) if both else None


def exit_value(opts: np.ndarray | None, strike: float, call: bool, f: float) -> tuple[float, str]:
    """A leg's value at exit: its close if traded, else its settlement price, else its value against the future."""
    if opts is not None:
        m = opts[(opts[:, 0] == strike) & (opts[:, 1] == float(call))]
        if len(m):
            r = m[0]
            if r[4] > 0 and r[2] > 0:
                return float(r[2]), "close"
            if r[3] > 0:
                return float(r[3]), "settle"
    return (max(f - strike, 0.0) if call else max(strike - f, 0.0)), "future"


def week_last(days: np.ndarray) -> list[bool]:
    """For each yyyymmdd day, whether it is the last of the list's days in its calendar week."""
    wk = [np.datetime64(f"{int(d) // 10000:04d}-{int(d) // 100 % 100:02d}-{int(d) % 100:02d}") for d in days]
    weeks = [int((w - np.datetime64("1970-01-05")).astype(np.int64)) // 7 for w in wk]  # Monday-based weeks
    return [i == len(weeks) - 1 or weeks[i + 1] != weeks[i] for i in range(len(weeks))]


def path(c: Ctx10, sym: str, p: Period10) -> list[float] | None:
    """The period future's prices from entry to exit (a missing day keeps the last price), or None when the
    stock has a corporate-action adjustment in the period (round 10's rule) or no entry price."""
    first = price(contract(c.fut[p.entry].get(sym), p.expiry))
    if not math.isfinite(first):
        return None
    out = [first]
    cash = c.cash.get(sym)
    for i in range(p.entry + 1, p.exit + 1):
        now = price(contract(c.fut[i].get(sym), p.expiry))
        if not math.isfinite(now):
            out.append(out[-1])
            continue
        r = now / out[-1] - 1.0
        cr = float(cash[i]) if cash is not None else math.nan
        if (math.isfinite(cr) and abs(r - cr) > CA_GAP) or (not math.isfinite(cr) and abs(r) > MAX_FUT_MOVE):
            return None
        out.append(now)
    return out


def straddle(
    c: Ctx10, book: Book12, sym: str, p: Period10, short: bool, costs: Costs, hedge_mode: str = "daily"
) -> Trade | None:
    """hedge_mode: "daily" (re-set at every close), "weekly" (at entry and each week's last close) or "none"."""
    px = path(c, sym, p)
    if px is None:
        return None
    f0 = px[0]
    pair = atm_pair(book.get(p.month, {}).get("entry", {}).get(sym), f0)
    if pair is None:
        return None
    k = float(pair[0][0])
    prem = float(pair[0][2] + pair[1][2])
    years = r10._days(np.array([float(p.expiry)]))[0] - r10._days(c.days[p.entry : p.exit + 1].astype(np.float64))
    t = years / 365.0
    sig = implied_vol(prem, f0, k, float(t[0]))
    ex = book.get(p.month, {}).get("exit", {}).get(sym)
    cv, cs = exit_value(ex, k, True, px[-1])
    pv, ps_ = exit_value(ex, k, False, px[-1])
    sign = 1.0 if short else -1.0
    legs = sign * (prem - cv - pv)
    legs -= sum(costs.opt(float(o[2]), f0, sell=short) for o in pair)
    legs -= costs.opt(cv, f0, sell=not short) + costs.opt(pv, f0, sell=not short)
    weeks = week_last(c.days[p.entry : p.exit + 1])
    hedge, h = 0.0, 0.0
    for j in range(len(px) - 1):
        if hedge_mode != "none" and (j == 0 or hedge_mode == "daily" or weeks[j]):
            new = sign * (2.0 * b76(px[j], k, sig, float(t[j]))[1] - 1.0)  # futures against the straddle's delta
            hedge -= costs.fut(abs(new - h) * px[j], buy=new > h)
            h = new
        hedge += h * (px[j + 1] - px[j])
    hedge -= costs.fut(abs(h) * px[-1], buy=h < 0)
    return Trade((legs + hedge) / f0, legs / f0, hedge / f0, (cs, ps_))


# ------------------------------------------------------------------ signals and books


def universe(c: Ctx10, p: Period10) -> list[str]:
    oi = {s: float(o[:, 4].sum()) for s, o in c.opt.get(p.signal, {}).items()}
    return [s for s, _ in sorted(oi.items(), key=lambda x: (-x[1], x[0]))[:UNIVERSE]]


def atm_iv(c: Ctx10, sym: str, p: Period10) -> float:
    got = r10._ivs(Here(c, p.signal, p.expiry), sym)
    if got is None:
        return math.nan
    f, iv = got
    strikes = sorted({k for k, call in iv if (k, not call) in iv}, key=lambda k: (abs(k - f), k))
    return 0.5 * (iv[(strikes[0], True)] + iv[(strikes[0], False)]) if strikes else math.nan


def realised_vol(c: Ctx10, sym: str, p: Period10) -> float:
    cash = c.cash.get(sym)
    if cash is None or p.signal + 1 < HV_DAYS:
        return math.nan
    r = cash[p.signal + 1 - HV_DAYS : p.signal + 1]
    r = r[np.isfinite(r)]
    return float(np.std(r, ddof=1) * math.sqrt(252)) if len(r) >= HV_MIN else math.nan


@dataclass
class Row:
    month: int
    net: float
    legs: float
    hedge: float
    long: float
    short: float
    held: int


Book = Callable[["Run12", Period10, Point], Row | None]


@dataclass
class Run12:
    c: Ctx10
    book: Book12
    costs: Costs
    cache: dict[Any, Trade | None]

    def trade(self, sym: str, p: Period10, short: bool, hedge: str = "daily") -> Trade | None:
        key = (sym, p.month, short, self.costs.scale, hedge)
        if key not in self.cache:
            self.cache[key] = straddle(self.c, self.book, sym, p, short, self.costs, hedge)
        return self.cache[key]


def _short_book(r: Run12, p: Period10, chosen: list[str], k: int, hedge: str = "daily") -> Row | None:
    ts = [t for t in (r.trade(s, p, True, hedge) for s in chosen) if t is not None]
    if len(ts) * 2 < k:
        return None
    net = float(np.mean([t.ret for t in ts]))
    return Row(p.month, net, float(np.mean([t.legs for t in ts])), float(np.mean([t.hedge for t in ts])), net, 0.0,
               len(ts))  # fmt: skip


def short_straddles(r: Run12, p: Period10, q: Point) -> Row | None:
    k = int(q["k"])
    return _short_book(r, p, universe(r.c, p)[:k], k, str(q.get("hedge", "daily")))


def dearest(r: Run12, p: Period10, q: Point) -> Row | None:
    k = int(q["k"])
    iv = {s: atm_iv(r.c, s, p) for s in universe(r.c, p)}
    ranked = sorted(((v, s) for s, v in iv.items() if math.isfinite(v)), key=lambda x: (-x[0], x[1]))
    return _short_book(r, p, [s for _, s in ranked[:k]], k, str(q.get("hedge", "daily")))


def vol_gap(r: Run12, p: Period10, q: Point) -> Row | None:
    n = int(q["n"])
    cand = []
    for s in universe(r.c, p):
        g = realised_vol(r.c, s, p) - atm_iv(r.c, s, p)
        if math.isfinite(g) and r.trade(s, p, True) is not None:
            cand.append((g, s))
    if len(cand) < MIN_MULT * n:
        return None
    cand.sort(key=lambda x: (-x[0], x[1]))
    longs = [r.trade(s, p, False) for _, s in cand[:n]]
    shorts = [r.trade(s, p, True) for _, s in cand[-n:]]
    lt = [t for t in longs if t is not None]
    st = [t for t in shorts if t is not None]
    lg, sh = float(np.mean([t.ret for t in lt])), float(np.mean([t.ret for t in st]))
    legs = float(np.mean([t.legs for t in lt])) + float(np.mean([t.legs for t in st]))
    hedge = float(np.mean([t.hedge for t in lt])) + float(np.mean([t.hedge for t in st]))
    return Row(p.month, lg + sh, legs, hedge, lg, sh, len(lt) + len(st))


def grid(**axes: tuple[object, ...]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


@dataclass
class Idea12:
    book: Book
    grid: list[Point]


IDEAS12: dict[str, Idea12] = {
    "short_straddles": Idea12(short_straddles, grid(k=(20, 50))),
    "vol_gap": Idea12(vol_gap, grid(n=(10, 20))),
    "dearest": Idea12(dearest, grid(k=(10, 20))),
}
LABELS12 = {
    "short_straddles": "67. Short hedged straddles",
    "vol_gap": "68. Volatility gap",
    "dearest": "69. Dearest options (mine)",
}


# ------------------------------------------------------------------ fit and test


@dataclass
class Result:
    months: np.ndarray
    net: np.ndarray
    legs: np.ndarray
    hedge: np.ndarray
    long: np.ndarray
    short: np.ndarray
    mkt: np.ndarray
    skipped: int


def run_idea(r: Run12, ps: list[Period10], idea: Idea12, q: Point) -> Result:
    mk = r10.market_by_period(r.c, ps)
    rows, skipped = [], 0
    for p in ps:
        row = idea.book(r, p, q)
        if row is None:
            skipped += 1
            row = Row(p.month, 0.0, 0.0, 0.0, 0.0, 0.0, 0)
        rows.append((row.month, row.net, row.legs, row.hedge, row.long, row.short, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 7)
    return Result(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, 5], a[:, 6], skipped)


def window(ps: list[Period10], lo: int, hi: int) -> list[Period10]:
    return [p for p in ps if lo <= p.month <= hi]


def passes12(s: dict[str, Any], alpha: float = ALPHA12) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < alpha)


def fit12(name: str, r: Run12, ps: list[Period10], ideas: dict[str, Idea12] | None = None) -> dict[str, Any]:
    idea = (ideas or IDEAS12)[name]
    fps = window(ps, *FIT10)
    rows = []
    for q in idea.grid:
        res = run_idea(r, fps, idea, q)
        x, b = excess_over_market(res.months, res.net, res.mkt)
        st = summarise(res.months, x)
        share = res.skipped / max(len(fps), 1)
        rows.append({**q, **st, "beta": b, "raw_ann_return": float(res.net.mean() * 12), "skipped": res.skipped,
                     "skipped_share": share, "qualifies": qualifies(st) and share <= MAX_SKIP_FIT})  # fmt: skip
    good = [x for x in rows if x["qualifies"]]
    frozen = max(good, key=lambda x: x["sharpe"]) if good else None
    return {"idea": name, "fit": list(FIT10), "grid_points": len(rows), "qualifying": len(good), "frozen": frozen,
            "grid": rows}  # fmt: skip


def test12(
    name: str, rule: dict[str, Any], r: Run12, ps: list[Period10], ideas: dict[str, Idea12], alpha: float
) -> dict[str, Any]:
    idea = ideas[name]
    q = {k: rule[k] for k in rule["params"]}
    tps = window(ps, *TEST10)
    beta = float(rule["beta"])
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")

    def stats(res: Result, s: np.ndarray | None = None) -> dict[str, Any]:
        x, _ = excess_over_market(res.months, res.net if s is None else s, res.mkt, beta)
        return {k: summarise(res.months, x)[k] for k in keep}

    res = run_idea(r, tps, idea, q)
    x, _ = excess_over_market(res.months, res.net, res.mkt, beta)
    main = summarise(res.months, x)
    r2 = Run12(r.c, r.book, Costs(2.0), {})
    worst = int(np.argmin(x))
    checks: dict[str, Any] = {
        "double_costs": stats(run_idea(r2, tps, idea, q)),
        "2021_2023": stats(run_idea(r, window(tps, 202101, 202312), idea, q)),
        "2024_on": stats(run_idea(r, window(tps, 202401, TEST10[1]), idea, q)),
        "raw": {k: summarise(res.months, res.net)[k] for k in keep},
        "option_legs_a_year": float(res.legs.mean() * 12),
        "hedge_a_year": float(res.hedge.mean() * 12),
    }
    if name == "vol_gap":
        checks["long_straddles_raw"] = {k: summarise(res.months, res.long)[k] for k in keep}
        checks["short_straddles_raw"] = {k: summarise(res.months, res.short)[k] for k in keep}
    return {
        "idea": name, "rule": q, "beta": beta, "test": list(TEST10), **main,
        "monthly": [[int(a), float(v)] for a, v in zip(res.months, x, strict=True)],
        "worst_period": [int(res.months[worst]), float(x[worst])], "skipped": res.skipped,
        "bar": alpha, "passes": passes12(main, alpha), "checks": checks,
    }  # fmt: skip


# ------------------------------------------------------------------ data check


def check12(r: Run12, ps: list[Period10]) -> dict[str, Any]:
    fps = window(ps, *FIT10)
    k = min(int(q["k"]) for q in IDEAS12["short_straddles"].grid)
    shares, sources, ca, chosen_n = [], {"close": 0, "settle": 0, "future": 0}, 0, 0
    for p in fps:
        chosen = universe(r.c, p)[:k]
        held = 0
        for s in chosen:
            chosen_n += 1
            if path(r.c, s, p) is None:
                ca += 1
                continue
            t = r.trade(s, p, True)
            if t is None:
                continue
            held += 1
            for src in t.exit_sources:
                sources[src] += 1
        shares.append(held / max(len(chosen), 1))
    bad = sum(1 for x in shares if x < MIN_ENTRY_SHARE) / max(len(shares), 1)
    legs = max(sum(sources.values()), 1)
    fut_share = sources["future"] / legs
    uni = [len(universe(r.c, p)) for p in fps]
    return {
        "fit_periods": len(fps),
        "k_checked": k,
        "universe_median": float(np.median(uni)),
        "universe_min": int(min(uni)),
        "held_share_median": float(np.median(shares)),
        "periods_below_80pct": bad,
        "exit_sources": sources,
        "exit_valued_on_future_share": fut_share,
        "corporate_action_stock_periods": ca,
        "corporate_action_share": ca / max(chosen_n, 1),
        "passes_plan_check": bool(bad <= MAX_BAD_PERIODS and fut_share <= MAX_FUTURE_EXITS),
    }


# ------------------------------------------------------------------ main


def main(stage: str) -> None:
    OUT12.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = periods12(c)
    book = load_book(c, ps)
    run = Run12(c, book, Costs(), {})
    if stage == "parse":
        print(f"{len(ps)} periods, {sum(len(v.get('entry', {})) for v in book.values())} stock-entry chains")
    elif stage == "check":
        out = check12(run, ps)
        save(OUT12 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        frozen = {}
        for name, idea in IDEAS12.items():
            res = fit12(name, run, ps)
            save(OUT12 / f"{name}_fit.json", res)
            fz = res["frozen"]
            keys = list(idea.grid[0])
            frozen[name] = None if fz is None else {"params": keys, **{k: fz[k] for k in keys}, "beta": fz["beta"],
                                                    "sharpe": fz["sharpe"], "t_nw": fz["t_nw"],
                                                    "ann_return": fz["ann_return"]}  # fmt: skip
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen[name])
        save(OUT12 / "frozen.json", frozen)
    elif stage == "test":
        frozen = json.loads((OUT12 / "frozen.json").read_text())
        for name, rule in frozen.items():
            if rule is None:
                continue
            res = test12(name, rule, run, ps, IDEAS12, ALPHA12)
            save(OUT12 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
