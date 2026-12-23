"""Round 270: delta-hedged stock straddles sorted by idiosyncratic volatility (docs/round270_plan.md), idea 374.

On each monthly expiry day, F&O stocks are sorted on the volatility of their daily share returns beyond Nifty over the
past 60 file days (Cao and Han 2013). At the next close the book sells round 12's at-the-money straddle on the most
volatile group and buys it on the calmest, equal notional, hedged at every close with the stock future using Black-76
deltas from that day's implied volatility, and closes everything at the close of the day before the next expiry.

Usage: python r270.py legs | check | fit | costs | test
"""

from __future__ import annotations

import json
import math
import pickle
import sys
import zipfile
from dataclasses import dataclass
from datetime import date
from typing import Any

import numpy as np
import r10
import r12
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r7 import GST, NSE_OPT, SEBI, STAMP_OPT, STT_OPT, _date, b76, implied_vol
from r9 import file_for
from r10 import NEAR_DAYS, Ctx10, Here, Period10, contract, price
from r65 import idio_vol
from r251 import round_trip
from scipy import stats

OUT270 = ROOT / "results" / "round270"
LEGS270 = ROOT / "data" / "india" / "legs270.pkl"
N_TESTS270 = 376  # India ideas to 376 (374 to 376 assigned to this batch); this round is idea 374
ALPHA270 = 0.05 / N_TESTS270
FIT270 = (201607, 202012)
TEST270 = (202101, 202611)
IDEA = "ivol_straddles"
GRID = (5, 3)  # quintiles, terciles
IVOL_DAYS = 60
MIN_UNIVERSE, MIN_DAY_SHARE, MAX_FLAT = 60, 0.90, 0.10
SLIP_PCT, SLIP_MIN = 0.01, 0.5  # option slippage per leg per order: the larger of 1% of premium and Rs 0.5 a share
BROKER_NOTIONAL = 20 / 1e6  # Rs 20 an order on Rs 10 lakh of notional (round 12)
IV_LO, IV_HI = 0.01, 3.0

Legs = dict[tuple[int, str], dict[int, tuple[float, float]]]  # (month, symbol) -> day index -> (call, put) values


# ------------------------------------------------------------------ the signal and the universe


def ivol(c: Ctx10, p: Period10, sym: str) -> float:
    """Round 65's idiosyncratic volatility over the 60 file days ending on the signal day."""
    return idio_vol(Here(c, p.signal, p.expiry), sym, IVOL_DAYS)


def priced_pair(opts: np.ndarray | None, f: float) -> float | None:
    """The strike nearest f at which a call and a put both traded with a positive close (round 10's columns)."""
    if opts is None or not math.isfinite(f):
        return None
    ok = opts[(opts[:, 3] > 0) & (opts[:, 2] > 0)]
    calls = {float(r[0]) for r in ok if r[1] == 1}
    puts = {float(r[0]) for r in ok if r[1] == 0}
    both = sorted(calls & puts, key=lambda k: (abs(k - f), k))
    return both[0] if both else None


def universe(c: Ctx10, p: Period10) -> list[tuple[float, str]]:
    """(idiosyncratic volatility, symbol) for the stocks with a signal and a priced straddle on the signal day."""
    out = []
    for sym, opts in sorted(c.opt.get(p.signal, {}).items()):
        f = price(contract(c.fut[p.signal].get(sym), p.expiry))
        if priced_pair(opts, f) is None:
            continue
        v = ivol(c, p, sym)
        if math.isfinite(v):
            out.append((v, sym))
    return sorted(out)


def groups(u: list[tuple[float, str]], q: int) -> tuple[list[str], list[str]]:
    """(calmest group, most volatile group), each len(u) // q names."""
    n = len(u) // q
    return [s for _, s in u[:n]], [s for _, s in u[len(u) - n :]]


# ------------------------------------------------------------------ the daily legs


def mark(close: float, settle: float, traded: float) -> float:
    if traded > 0 and close > 0:
        return close
    return settle if settle > 0 else math.nan


def _day(d: int) -> int:
    return date(d // 10000, d // 100 % 100, d % 100).toordinal()


def parse_legs(text: str, expiry: int, want: dict[str, float]) -> dict[str, tuple[float, float]]:
    """symbol -> (call value, put value) at the wanted strike, for options expiring within NEAR_DAYS of expiry."""
    lines = text.splitlines()
    head = [h.strip() for h in lines[0].split(",")]
    ix = {h: i for i, h in enumerate(head)}
    if "INSTRUMENT" in ix:
        col = [ix[k] for k in ("INSTRUMENT", "SYMBOL", "EXPIRY_DT", "STRIKE_PR", "OPTION_TYP", "CLOSE", "SETTLE_PR",
                               "CONTRACTS")]  # fmt: skip
        inst = "OPTSTK"
    else:
        col = [ix[k] for k in ("FinInstrmTp", "TckrSymb", "FininstrmActlXpryDt", "StrkPric", "OptnTp", "ClsPric",
                               "SttlmPric", "TtlTradgVol")]  # fmt: skip
        inst = "STO"
    target = _day(expiry)
    seen: dict[str, bool] = {}
    got: dict[str, list[float]] = {}
    for ln in lines[1:]:
        r = ln.split(",")
        if len(r) <= max(col) or r[col[0]].strip() != inst:
            continue
        sym = r[col[1]].strip()
        k = want.get(sym)
        if k is None:
            continue
        try:
            if abs(float(r[col[3]]) - k) > 1e-6:
                continue
            es = r[col[2]].strip()
            if es not in seen:
                seen[es] = abs(_day(_date(es)) - target) <= NEAR_DAYS
            if not seen[es]:
                continue
            v = mark(r10._num(r[col[5]].strip()), r10._num(r[col[6]].strip()), r10._num(r[col[7]].strip()))
        except ValueError:
            continue
        typ = r[col[4]].strip()
        if typ in ("CE", "PE"):
            got.setdefault(sym, [math.nan, math.nan])[0 if typ == "CE" else 1] = v
    return {s: (v[0], v[1]) for s, v in got.items()}


def entry_strike(c: Ctx10, book: r12.Book12, sym: str, p: Period10) -> float | None:
    px = r12.path(c, sym, p)
    if px is None:
        return None
    pair = r12.atm_pair(book.get(p.month, {}).get("entry", {}).get(sym), px[0])
    return None if pair is None else float(pair[0][0])


def build_legs(c: Ctx10, ps: list[Period10], book: r12.Book12) -> Legs:
    if LEGS270.exists():
        out: Legs = pickle.loads(LEGS270.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return out
    out = {}
    for p in ps:
        want = {}
        for _, sym in universe(c, p):
            k = entry_strike(c, book, sym, p)
            if k is not None:
                want[sym] = k
        for i in range(p.entry + 1, p.exit):
            path = file_for(int(c.days[i]))
            if path is None or not want:
                continue
            with zipfile.ZipFile(path) as z:
                name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
                got = parse_legs(z.read(name).decode("utf-8", "replace"), p.expiry, want)
            for sym, v in got.items():
                out.setdefault((p.month, sym), {})[i] = v
        print(f"legs {p.month}: {len(want)} stocks", file=sys.stderr, flush=True)
    LEGS270.write_bytes(pickle.dumps(out))
    return out


# ------------------------------------------------------------------ one straddle


def opt_cost(prem: float, f0: float, sell: bool, scale: float) -> float:
    """Charges and slippage per share for one option order (round 7 and 9's charges, round 12's brokerage)."""
    fees = (NSE_OPT * prem + SEBI * prem + BROKER_NOTIONAL * f0) * (1 + GST)
    tax = STT_OPT * prem if sell else STAMP_OPT * prem
    return scale * (tax + fees + max(SLIP_PCT * prem, SLIP_MIN))


def solve(value: float, f: float, k: float, t: float) -> float:
    """That day's implied volatility of the straddle, or NaN if it cannot be solved within 1% to 300%."""
    if not (math.isfinite(value) and value > abs(f - k) and t > 0 and f > 0):
        return math.nan
    v = implied_vol(value, f, k, t)
    return v if IV_LO <= v <= IV_HI else math.nan


@dataclass(frozen=True)
class Trade:
    ret: float  # per rupee of the future's entry price
    legs: float
    hedge: float
    kept: int  # hedge days on which the previous day's volatility was kept
    days: int
    exit_sources: tuple[str, str]


def straddle(c: Ctx10, book: r12.Book12, legs: Legs, sym: str, p: Period10, short: bool, scale: float) -> Trade | None:
    px = r12.path(c, sym, p)
    if px is None:
        return None
    f0 = px[0]
    pair = r12.atm_pair(book.get(p.month, {}).get("entry", {}).get(sym), f0)
    if pair is None:
        return None
    k = float(pair[0][0])
    prem = float(pair[0][2] + pair[1][2])
    t = (_day(p.expiry) - np.array([_day(int(d)) for d in c.days[p.entry : p.exit + 1]])) / 365.0
    sig = solve(prem, f0, k, float(t[0]))
    if not math.isfinite(sig):
        sig = implied_vol(prem, f0, k, float(t[0]))  # round 12's entry volatility, unbounded
    ex = book.get(p.month, {}).get("exit", {}).get(sym)
    cv, cs = r12.exit_value(ex, k, True, px[-1])
    pv, ps_ = r12.exit_value(ex, k, False, px[-1])
    sign = 1.0 if short else -1.0
    leg = sign * (prem - cv - pv)
    leg -= sum(opt_cost(float(o[2]), f0, short, scale) for o in pair)
    leg -= opt_cost(cv, f0, not short, scale) + opt_cost(pv, f0, not short, scale)
    side = round_trip(scale) / 2.0
    daily = legs.get((p.month, sym), {})
    hedge, h, kept = 0.0, 0.0, 0
    for j in range(len(px) - 1):
        if j > 0:
            cl, pt = daily.get(p.entry + j, (math.nan, math.nan))
            s = solve(cl + pt, px[j], k, float(t[j]))
            if math.isfinite(s):
                sig = s
            else:
                kept += 1
        new = sign * (2.0 * b76(px[j], k, sig, float(t[j]))[1] - 1.0)  # futures against the straddle's delta
        hedge -= side * abs(new - h) * px[j]
        h = new
        hedge += h * (px[j + 1] - px[j])
    hedge -= side * abs(h) * px[-1]
    return Trade((leg + hedge) / f0, leg / f0, hedge / f0, kept, max(len(px) - 2, 0), (cs, ps_))


@dataclass
class Run:
    c: Ctx10
    book: r12.Book12
    legs: Legs
    scale: float
    cache: dict[Any, Trade | None]
    unis: dict[int, list[tuple[float, str]]]

    def trade(self, sym: str, p: Period10, short: bool) -> Trade | None:
        key = (sym, p.month, short)
        if key not in self.cache:
            self.cache[key] = straddle(self.c, self.book, self.legs, sym, p, short, self.scale)
        return self.cache[key]

    def uni(self, p: Period10) -> list[tuple[float, str]]:
        if p.month not in self.unis:
            self.unis[p.month] = universe(self.c, p)
        return self.unis[p.month]

    def at(self, scale: float) -> Run:
        return Run(self.c, self.book, self.legs, scale, {}, self.unis)


@dataclass
class Month:
    net: float
    legs: float
    hedge: float
    long: float
    short: float


def month(r: Run, p: Period10, q: int) -> Month | None:
    u = r.uni(p)
    if len(u) < MIN_UNIVERSE:
        return None
    calm, wild = groups(u, q)
    lo = [t for t in (r.trade(s, p, False) for s in calm) if t is not None]
    hi = [t for t in (r.trade(s, p, True) for s in wild) if t is not None]
    if 2 * len(lo) < len(calm) or 2 * len(hi) < len(wild):
        return None
    lg, sh = float(np.mean([t.ret for t in lo])), float(np.mean([t.ret for t in hi]))
    legs = float(np.mean([t.legs for t in lo]) + np.mean([t.legs for t in hi]))
    hedge = float(np.mean([t.hedge for t in lo]) + np.mean([t.hedge for t in hi]))
    return Month(lg + sh, legs, hedge, lg, sh)


@dataclass
class Series:
    months: np.ndarray
    net: np.ndarray
    legs: np.ndarray
    hedge: np.ndarray
    long: np.ndarray
    short: np.ndarray
    mkt: np.ndarray
    flat: int


def run(r: Run, ps: list[Period10], q: int) -> Series:
    mk = r10.market_by_period(r.c, ps)
    rows, flat = [], 0
    for p in ps:
        m = month(r, p, q)
        if m is None:
            flat += 1
            m = Month(0.0, 0.0, 0.0, 0.0, 0.0)
        rows.append((p.month, m.net, m.legs, m.hedge, m.long, m.short, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 7)
    return Series(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, 5], a[:, 6], flat)


def qualifies270(s: dict[str, Any], flat_share: float) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"] and flat_share <= MAX_FLAT)


# ------------------------------------------------------------------ check, fit, test


def check(r: Run, fps: list[Period10]) -> dict[str, Any]:
    sizes = [len(r.uni(p)) for p in fps]
    day_share = float(np.mean([n >= MIN_UNIVERSE for n in sizes]))
    res: dict[str, Any] = {"fit_periods": len(fps), "universe_median": float(np.median(sizes)),
                           "universe_min": int(min(sizes)), "universe_max": int(max(sizes)),
                           "share_with_60": day_share, "universe_ok": day_share >= MIN_DAY_SHARE}  # fmt: skip
    rho_iv: list[float] = []
    rho_gap: list[float] = []
    kept, days = 0, 0
    sources = {"close": 0, "settle": 0, "future": 0}
    for p in fps:
        u = r.uni(p)
        iv = [r12.atm_iv(r.c, s, p) for _, s in u]
        gap = [r12.realised_vol(r.c, s, p) - v for (_, s), v in zip(u, iv, strict=True)]
        x = np.array([v for v, _ in u])
        for vals, out in ((iv, rho_iv), (gap, rho_gap)):
            y = np.array(vals)
            ok = np.isfinite(y)
            if ok.sum() >= 10:
                out.append(float(stats.spearmanr(x[ok], y[ok])[0]))
        for _, s in u:
            t = r.trade(s, p, True)
            if t is not None:
                kept += t.kept
                days += t.days
                for src in t.exit_sources:
                    sources[src] += 1
    for q in GRID:
        fl = run(r, fps, q).flat
        res[f"q{q}"] = {"flat": fl, "flat_share": fl / len(fps), "ok": fl / len(fps) <= MAX_FLAT}
    legs = max(sum(sources.values()), 1)
    res.update({"vol_kept_share": kept / max(days, 1), "hedge_days": days, "exit_sources": sources,
                "exit_not_close_share": (sources["settle"] + sources["future"]) / legs,
                "rank_corr_with_atm_iv_round12_dearest": float(np.mean(rho_iv)),
                "rank_corr_with_rv_minus_iv_round12_vol_gap": float(np.mean(rho_gap)),
                "passes_plan_check": bool(res["universe_ok"] and any(res[f"q{q}"]["ok"] for q in GRID))})  # fmt: skip
    return res


def describe(s: Series, beta: float | None = None) -> tuple[dict[str, Any], np.ndarray, float]:
    x, b = excess_over_market(s.months, s.net, s.mkt, beta)
    return summarise(s.months, x), x, b


def short_stats(months: np.ndarray, r: np.ndarray) -> dict[str, Any]:
    s = summarise(months, r)
    return {k: s[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years")}


def window(ps: list[Period10], lo: int, hi: int) -> list[Period10]:
    return [p for p in ps if lo <= p.month <= hi]


def load() -> tuple[Run, list[Period10]]:
    c = r10.load10()
    ps = r12.periods12(c)
    book = r12.load_book(c, ps)
    legs = build_legs(c, ps, book)
    return Run(c, book, legs, 1.0, {}, {}), ps


def main(stage: str) -> None:
    OUT270.mkdir(parents=True, exist_ok=True)
    r, ps = load()
    fps, tps = window(ps, *FIT270), window(ps, *TEST270)
    if stage == "legs":
        print(len(r.legs), "stock periods with daily legs")
        return
    if stage == "check":
        res = check(r, fps)
        save(OUT270 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT270 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [q for q in GRID if dc[f"q{q}"]["ok"]]
    if stage == "fit":
        rows, gross = [], []
        r0 = r.at(0.0)
        for q in grid:
            sr = run(r, fps, q)
            s, _, beta = describe(sr)
            g, _, _ = describe(run(r0, fps, q))
            row = {"q": q, **s, "beta": beta, "flat": sr.flat, "raw": short_stats(sr.months, sr.net),
                   "long_side_raw": short_stats(sr.months, sr.long), "short_side_raw": short_stats(sr.months, sr.short),
                   "option_legs_a_year": float(sr.legs.mean() * 12), "hedge_a_year": float(sr.hedge.mean() * 12),
                   "qualifies": qualifies270(s, sr.flat / len(fps))}  # fmt: skip
            rows.append(row)
            gross.append({"q": q, "ann_return_before_costs": g["ann_return"], "t_nw": g["t_nw"],
                          "years_up": g["years_up"], "years": g["years"]})  # fmt: skip
            print("fit q", q, round(s["ann_return"], 4), "t", round(s["t_nw"], 2), s["years_up"], "/", s["years"],
                  "gross", round(g["ann_return"], 4), "beta", round(beta, 3), "flat", sr.flat, flush=True)  # fmt: skip
        best = max((x for x in rows if x["qualifies"]), key=lambda x: x["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("q", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT270 / "fit.json", {"idea": IDEA, "fit": list(FIT270), "grid": rows})
        save(OUT270 / "gross.json", gross)
        save(OUT270 / "frozen.json", {IDEA: frozen})
        print("frozen", frozen)
    elif stage == "costs":
        # Described after the fit, not counted: which part of the plan's costs sank the book (nothing here qualifies).
        global SLIP_PCT, SLIP_MIN
        out: dict[str, Any] = {"note": "described after the fit; not part of the plan; cannot qualify or be tested"}
        for name, pct, lo in (
            ("plan", 0.01, 0.5),
            ("slippage_1pct_no_floor", 0.01, 0.0),
            ("round12_slippage_2pct_min_0.05", 0.02, 0.05),
            ("no_option_slippage", 0.0, 0.0),
        ):
            SLIP_PCT, SLIP_MIN = pct, lo
            out[name] = {}
            for q in grid:
                sr = run(r.at(1.0), fps, q)
                st, x, beta = describe(sr)
                out[name][f"q{q}"] = {**short_stats(sr.months, x), "beta": beta,
                                      "option_legs_a_year": float(sr.legs.mean() * 12),
                                      "hedge_a_year": float(sr.hedge.mean() * 12)}  # fmt: skip
                print(name, q, round(st["ann_return"], 4), round(st["t_nw"], 2), flush=True)
        save(OUT270 / "costs_described.json", out)
    elif stage == "test":
        rule = json.loads((OUT270 / "frozen.json").read_text())[IDEA]
        if rule is None:
            raise SystemExit("nothing frozen")
        q, beta = int(rule["q"]), float(rule["beta"])
        sr = run(r, tps, q)
        _, x, _ = describe(sr, beta)
        _, x15, _ = describe(run(r.at(1.5), tps, q), beta)
        _, x2, _ = describe(run(r.at(2.0), tps, q), beta)
        g, _, _ = describe(run(r.at(0.0), tps, q), beta)
        v = judge(sr.months, x, x15, ALPHA270)
        more: dict[str, Any] = {"double_costs": short_stats(sr.months, x2),
                                "before_costs": {"ann_return": g["ann_return"], "t_nw": g["t_nw"]}}  # fmt: skip
        for name, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, TEST270[1])):
            sel = (sr.months >= lo) & (sr.months <= hi)
            more[name] = short_stats(sr.months[sel], x[sel])
        more.update({"long_side_raw": short_stats(sr.months, sr.long),
                     "short_side_raw": short_stats(sr.months, sr.short), "raw": short_stats(sr.months, sr.net),
                     "option_legs_a_year": float(sr.legs.mean() * 12),
                     "hedge_a_year": float(sr.hedge.mean() * 12)})  # fmt: skip
        out = {"idea": IDEA, "rule": rule, "test": list(TEST270), **v, "flat": sr.flat, "more": more,
               "monthly": [[int(a), float(b)] for a, b in zip(sr.months, x, strict=True)]}  # fmt: skip
        save(OUT270 / f"test_{IDEA}.json", out)
        print({k: v[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "p_bootstrap", "years_up", "years",
                                 "passes")}, "x1.5", v["costs_x1.5"])  # fmt: skip
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
