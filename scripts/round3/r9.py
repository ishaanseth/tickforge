"""Round 9 (see docs/round9_plan.md): round 7's frozen delta-hedged straddle on Bank Nifty and on weekly options.

Usage: python r9.py download | check | test
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sys
import time
import zipfile
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
import r7
from r3common import ROOT, save, summarise
from r5common import CARRY, Mkt, build, read, side_costs, to_date
from r7 import (
    DATA7,
    GST,
    NSE_OPT,
    SEBI,
    SLIP_MIN,
    SLIP_PCT,
    STAMP_OPT,
    STT_OPT,
    Opt,
    _date,
    b76,
    implied_vol,
    intrinsic,
    straddle_strike,
    urls,
)

DATA9 = ROOT / "data" / "nsefo"
OUT9 = ROOT / "results" / "round9"
FIRST9, LAST9 = 20160501, 20261216
N_TESTS9 = 57
ALPHA9 = 0.05 / N_TESTS9
SYMBOLS = ("NIFTY", "BANKNIFTY")
LOT = {"NIFTY": 75, "BANKNIFTY": 30}
LEG = {"NIFTY": "nifty", "BANKNIFTY": "bank"}
WEEK_DAYS = 10  # consecutive expiries at most this many calendar days apart make a weekly period
MAX_SKIPPED = 0.05
# Months where round 7's own run was wrong, found by this check (see the plan's second amendment).
ROUND7_ERROR = {
    202504: "round 7 sold the contract listed for 30 Apr 2025 but settled it at the 24 Apr close",
    202505: "so round 7 entered May 2025 on 25 Apr instead of the day after 30 Apr",
}


# ------------------------------------------------------------------ reading NSE files


def parse_fo(text: str) -> dict[str, list[Opt]]:
    """Traded Nifty and Bank Nifty index options with a positive close, from either bhavcopy format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    out: dict[str, list[Opt]] = {s: [] for s in SYMBOLS}
    if not rows:
        return out
    keys = {k.strip() for k in rows[0] if k is not None}
    if "INSTRUMENT" in keys:
        f = {
            "inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR",
            "typ": "OPTION_TYP", "cl": "CLOSE", "n": "CONTRACTS", "want": "OPTIDX",
        }  # fmt: skip
    elif "FinInstrmTp" in keys:
        f = {
            "inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric",
            "typ": "OptnTp", "cl": "ClsPric", "n": "TtlTradgVol", "want": "IDO",
        }  # fmt: skip
    else:
        raise ValueError("unknown bhavcopy format")
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        sym = g[f["sym"]]
        if g[f["inst"]] != f["want"] or sym not in out or g[f["typ"]] not in ("CE", "PE"):
            continue
        try:
            close, traded = float(g[f["cl"]]), float(g[f["n"]] or 0)
        except ValueError:
            continue
        if close > 0 and traded > 0:
            out[sym].append(Opt(_date(g[f["exp"]]), float(g[f["k"]]), g[f["typ"]], close))
    return out


def file_for(d: int) -> Path | None:
    for path in (DATA9 / f"{d}.zip", DATA7 / f"{d}.zip"):
        if path.exists():
            return path
    return None


def read_fo(path: Path) -> dict[str, list[Opt]]:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return parse_fo(z.read(name).decode("utf-8", "replace"))


# ------------------------------------------------------------------ markets and periods


def bank_market(nifty: Mkt) -> Mkt:
    """Nifty Bank closes on Nifty's trading days (NaN where Yahoo has none), with Nifty's calendar."""
    d, _, cl = read("bank")
    at = dict(zip(d.tolist(), cl.tolist(), strict=True))
    close = np.array([at.get(int(x), np.nan) for x in nifty.dates])
    rc = np.r_[np.nan, close[1:] / close[:-1] - 1.0]
    return replace(nifty, name="bank", close=close, rc=rc)


@dataclass(frozen=True)
class Period9:
    entry: int  # index into the market's dates
    expiry: int
    expiry_date: int  # the day the contract actually expired
    contract: int = 0  # the contract's expiry as listed on the entry day (0: the same as expiry_date)


def real_expiries(book: dict[int, dict[str, list[Opt]]], sym: str) -> list[int]:
    """Expiry dates on which the symbol's contracts expiring that day traded: re-dated contracts drop out."""
    return sorted(d for d, opts in book.items() if any(o.expiry == d for o in opts[sym]))


NEAR_DAYS = 3  # a contract re-dated for a holiday keeps its old date in files listed before the change


def listed_near(opts: list[Opt], day: int) -> int | None:
    """The expiry listed in a file that is nearest to an actual expiry day, within NEAR_DAYS."""
    best: tuple[int, int] | None = None
    for e in {o.expiry for o in opts}:
        gap = abs((to_date(e) - to_date(day)).days)
        if gap <= NEAR_DAYS and (best is None or (gap, e) < best):
            best = (gap, e)
    return best[1] if best else None


def monthly_periods(m: Mkt, book: dict[int, dict[str, list[Opt]]], sym: str, real: list[int]) -> list[Period9]:
    """Round 7's way: after each monthly expiry, sell the latest contract of the next month listed that day.

    The period ends on the actual expiry nearest that contract's listed date. A month whose entry day has
    no file still ends on that month's last actual expiry, and its period is skipped when it is priced.
    """
    idx = {int(d): i for i, d in enumerate(m.dates)}
    real_set = [e for e in real if e in idx]
    if not real_set:
        return []
    first_month = real_set[0] // 100
    prev = max(e for e in real_set if e // 100 == first_month)
    out = []
    while True:
        entry = idx[prev] + 1
        y, mo = divmod(prev // 100, 100)
        nxt = (y + 1) * 100 + 1 if mo == 12 else prev // 100 + 1
        in_month = [e for e in real_set if e // 100 == nxt]
        if entry >= len(m.dates) or not in_month:
            break
        opts = book.get(int(m.dates[entry]), {}).get(sym, [])
        listed = [o.expiry for o in opts if o.expiry // 100 == nxt]
        end, contract = max(in_month), 0
        if listed:
            contract = max(listed)
            near = [e for e in real_set if abs((to_date(e) - to_date(contract)).days) <= NEAR_DAYS]
            if near:
                end = min(near, key=lambda e: (abs((to_date(e) - to_date(contract)).days), e))
        if idx[end] > entry:
            out.append(Period9(entry, idx[end], end, contract))
        prev = end
    return out


def make_periods(m: Mkt, expiries: list[int], weekly: bool) -> list[Period9]:
    idx = {int(d): i for i, d in enumerate(m.dates)}
    out = []
    for a, b in pairwise(expiries):
        if a not in idx or b not in idx:
            continue
        gap = (to_date(b) - to_date(a)).days
        if weekly and gap > WEEK_DAYS:
            continue
        entry = idx[a] + 1
        if entry < idx[b]:
            out.append(Period9(entry, idx[b], b))
    return out


# ------------------------------------------------------------------ the rule


def leg_cost9(o: Opt, side: str, settle: float, lot: int, scale: float = 1.0) -> float:
    """Round 7's charges per option leg in index points, with brokerage spread over the symbol's lot."""
    p = o.close
    fees = (NSE_OPT * p + SEBI * p + 20.0 / lot) * (1 + GST)
    slip = max(SLIP_PCT * p, SLIP_MIN)
    if side == "sell":
        return scale * (STT_OPT * p + fees + slip)
    return scale * (STAMP_OPT * p + fees + slip + STT_OPT * intrinsic(o, settle))


def years9(m: Mkt, a: int, b: int) -> float:
    return (to_date(int(m.dates[b])) - to_date(int(m.dates[a]))).days / 365.0


def hedge9(m: Mkt, leg: str, entry: int, expiry: int, k: float, price: float, scale: float) -> float | None:
    """Round 7's daily delta hedge in index points: futures against a short straddle, reset at every close."""
    s0 = float(m.close[entry])
    t0 = years9(m, entry, expiry)
    sig = implied_vol(price, s0 * math.exp(CARRY * t0), k, t0)
    buy, sell = side_costs(leg, scale)
    h, pnl = 0.0, 0.0
    for i in range(entry, expiry):
        s, nxt = float(m.close[i]), float(m.close[i + 1])
        if not (np.isfinite(s) and np.isfinite(nxt)):
            return None
        t = years9(m, i, expiry)
        new = 2.0 * b76(s * math.exp(CARRY * t), k, sig, t)[1] - 1.0
        d = new - h
        pnl -= (buy if d > 0 else sell) * abs(d) * s
        h = new
        pnl += h * (nxt - s) - h * CARRY * s * float(np.nan_to_num(m.caldays[i + 1])) / 365.0
    return pnl


def hedged_straddle9(
    m: Mkt, sym: str, opts: list[Opt] | None, p: Period9, scale: float = 1.0, options: bool = True
) -> float | None:
    """Return per rupee of notional of the frozen rule over one period; None if it cannot be priced."""
    if opts is None:
        return None
    spot, settle = float(m.close[p.entry]), float(m.close[p.expiry])
    if not (np.isfinite(spot) and np.isfinite(settle)):
        return None
    want = p.contract or p.expiry_date
    pair = straddle_strike([o for o in opts if o.expiry == want], spot)
    if pair is None:
        return None
    hp = hedge9(m, LEG[sym], p.entry, p.expiry, pair[0].strike, pair[0].close + pair[1].close, scale)
    if hp is None:
        return None
    opt = 0.0
    if options:
        for o in pair:
            opt += o.close - intrinsic(o, settle) - leg_cost9(o, "sell", settle, LOT[sym], scale)
    return (opt + hp) / spot


# ------------------------------------------------------------------ the four tests


@dataclass
class Ctx9:
    mkt: dict[str, Mkt]
    book: dict[int, dict[str, list[Opt]]]


@dataclass(frozen=True)
class Test9:
    sym: str
    weekly: bool
    lo: int  # first expiry date (inclusive)
    hi: int  # last expiry date (inclusive)


TESTS9 = {
    "bank_monthly": Test9("BANKNIFTY", False, 20170101, 20261130),
    "bank_weekly": Test9("BANKNIFTY", True, FIRST9, LAST9),
    "nifty_weekly": Test9("NIFTY", True, FIRST9, LAST9),
}
ALL_THREE = "all_three"
assert len(TESTS9) + 1 == N_TESTS9 - 53


def periods_for(c: Ctx9, t: Test9) -> list[Period9]:
    m = c.mkt[t.sym]
    ex = real_expiries(c.book, t.sym)
    if not t.weekly:
        ps = monthly_periods(m, c.book, t.sym, ex)
    else:
        ps = []
        for p in make_periods(m, ex, True):
            listed = listed_near(c.book.get(int(m.dates[p.entry]), {}).get(t.sym, []), p.expiry_date)
            ps.append(replace(p, contract=listed or 0))
    return [p for p in ps if t.lo <= p.expiry_date <= t.hi]


def run9(c: Ctx9, t: Test9, scale: float = 1.0, options: bool = True) -> tuple[np.ndarray, np.ndarray, int, int]:
    """(expiry months, each month's summed return, periods priced, periods skipped)."""
    m = c.mkt[t.sym]
    by_month: dict[int, float] = {}
    priced = skipped = 0
    for p in periods_for(c, t):
        opts = c.book.get(int(m.dates[p.entry]), {}).get(t.sym)
        x = hedged_straddle9(m, t.sym, opts, p, scale, options)
        if x is None:
            skipped += 1
            continue
        priced += 1
        mo = p.expiry_date // 100
        by_month[mo] = by_month.get(mo, 0.0) + x
    months = np.array(sorted(by_month), dtype=np.int64)
    return months, np.array([by_month[k] for k in months.tolist()]), priced, skipped


def combine(series: list[tuple[np.ndarray, np.ndarray]], lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    """Each month from lo to hi (yyyymm), the average of the series that have that month."""
    vals: dict[int, list[float]] = {}
    for months, r in series:
        for mo, x in zip(months.tolist(), r.tolist(), strict=True):
            if lo <= mo <= hi:
                vals.setdefault(mo, []).append(x)
    ms = np.array(sorted(vals), dtype=np.int64)
    return ms, np.array([float(np.mean(vals[k])) for k in ms.tolist()])


def futures_month(m: Mkt, months: np.ndarray) -> np.ndarray:
    """Nifty futures' excess return in each calendar month (the check's market)."""
    ym = m.dates // 100
    rc = np.nan_to_num(m.rc) - CARRY * np.nan_to_num(m.caldays) / 365.0
    return np.array([float(np.prod(1.0 + rc[ym == k]) - 1.0) for k in months.tolist()])


def passes9(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA9)


def report9(months: np.ndarray, r: np.ndarray, nifty: Mkt) -> dict[str, Any]:
    s = summarise(months, r)
    mk = futures_month(nifty, months)
    b = float(np.cov(r, mk)[0, 1] / np.var(mk, ddof=1)) if len(r) > 2 else 0.0
    beyond = summarise(months, r - b * mk)
    return {
        **s,
        "worst_month": float(r.min()),
        "test_beta": b,
        "beyond_market_at_test_beta": {k: beyond[k] for k in ("ann_return", "sharpe", "p_one_sided")},
        "monthly": [[int(a), float(v)] for a, v in zip(months, r, strict=True)],
        "bar": ALPHA9,
        "passes": passes9(s),
    }


def halves(months: np.ndarray, r: np.ndarray) -> dict[str, Any]:
    h = len(months) // 2
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    out = {}
    for tag, sl in (("first_half", slice(0, h)), ("second_half", slice(h, None))):
        s = summarise(months[sl], r[sl])
        out[tag] = {"from": int(months[sl][0]), "to": int(months[sl][-1]), **{k: s[k] for k in keep}}
    return out


def test_all(c: Ctx9) -> dict[str, dict[str, Any]]:
    nifty = c.mkt["NIFTY"]
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    out: dict[str, dict[str, Any]] = {}
    runs, runs2 = {}, {}
    for name, t in TESTS9.items():
        months, r, priced, skipped = run9(c, t)
        m2, r2, _, _ = run9(c, t, scale=2.0)
        runs[name], runs2[name] = (months, r), (m2, r2)
        dc = summarise(m2, r2)
        out[name] = {
            "test": name,
            "symbol": t.sym,
            "weekly": t.weekly,
            "periods": priced,
            "skipped": skipped,
            "skipped_share": skipped / max(priced + skipped, 1),
            **report9(months, r, nifty),
            "checks": {"double_costs": {k: dc[k] for k in keep}, **halves(months, r)},
        }
    lo = int(runs["bank_weekly"][0][0])
    hi = LAST9 // 100
    months, r = combine(list(runs.values()), lo, hi)
    m2, r2 = combine(list(runs2.values()), lo, hi)
    dc = summarise(m2, r2)
    out[ALL_THREE] = {
        "test": ALL_THREE,
        "of": list(TESTS9),
        **report9(months, r, nifty),
        "checks": {"double_costs": {k: dc[k] for k in keep}, **halves(months, r)},
    }
    return out


# ------------------------------------------------------------------ download, check and main


def trading_days(nifty: Mkt) -> list[int]:
    return [int(d) for d in nifty.dates if FIRST9 <= d <= LAST9]


def download(nifty: Mkt) -> None:
    import http.client
    import urllib.error
    import urllib.request

    DATA9.mkdir(parents=True, exist_ok=True)
    missing = []
    for d in trading_days(nifty):
        if file_for(d) is not None:
            continue
        for url in urls(d):
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})  # noqa: S310
            body = b""
            for _ in range(4):  # a dropped connection is retried; a missing file (HTTP error) is not
                try:
                    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                        body = resp.read()
                    break
                except urllib.error.HTTPError:
                    break
                except (http.client.IncompleteRead, urllib.error.URLError, TimeoutError, ConnectionError):
                    time.sleep(5)
            if not body:
                continue
            if body[:2] == b"PK":
                (DATA9 / f"{d}.zip").write_bytes(body)
                break
        else:
            missing.append(d)
        time.sleep(0.25)
    files = {d: file_for(d) for d in trading_days(nifty)}
    md5 = {str(d): hashlib.md5(p.read_bytes()).hexdigest() for d, p in files.items() if p}  # noqa: S324
    save(OUT9 / "source_md5.json", {"files": md5, "missing": missing})
    print("files", len(md5), "missing", len(missing))


def load9() -> Ctx9:
    """Reads every file once and caches the Nifty and Bank Nifty options in data/nsefo/options.pkl."""
    import pickle

    nifty = build("nifty")
    cache = DATA9 / "options.pkl"
    days = trading_days(nifty)
    book: dict[int, dict[str, list[Opt]]] = {}
    if cache.exists():
        book = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script from NSE's files
    if any(d not in book and file_for(d) is not None for d in days):
        for d in days:
            path = file_for(d)
            if path is not None and d not in book:
                book[d] = read_fo(path)
        cache.write_bytes(pickle.dumps(book))
    return Ctx9({"NIFTY": nifty, "BANKNIFTY": bank_market(nifty)}, book)


def check(c: Ctx9) -> dict[str, Any]:
    """Skipped periods for each test, and the hedge run with no options must make no money from nothing."""
    out: dict[str, Any] = {"days_with_file": len(c.book), "tests": {}}
    ok = True
    for name, t in TESTS9.items():
        ps = periods_for(c, t)
        m = c.mkt[t.sym]
        skipped = sum(
            hedged_straddle9(m, t.sym, c.book.get(int(m.dates[p.entry]), {}).get(t.sym), p) is None for p in ps
        )
        share = skipped / max(len(ps), 1)
        ok &= share <= MAX_SKIPPED
        out["tests"][name] = {
            "periods": len(ps),
            "skipped": skipped,
            "skipped_share": share,
            "first_expiry": ps[0].expiry_date if ps else None,
            "last_expiry": ps[-1].expiry_date if ps else None,
        }
    # Round 9's code must reproduce round 7's rule on Nifty's monthly expiries, period for period.
    m = c.mkt["NIFTY"]
    r7ctx = r7.Ctx(m, {d: v["NIFTY"] for d, v in c.book.items()})
    q = {"every": "daily", "when": "after"}
    mo7, x7, _, _ = r7.run_rule(r7ctx, r7.IDEAS7["hedged_straddle"], q, *r7.TEST7)
    mo9, x9, _, _ = run9(c, Test9("NIFTY", False, r7.TEST7[0] * 100 + 1, r7.TEST7[1] * 100 + 31))
    same_months = mo7.tolist() == mo9.tolist()
    diff = np.abs(x7 - x9) if same_months else np.array([np.inf])
    bad = [int(k) for k, v in zip(mo7.tolist(), diff.tolist(), strict=False) if v > 1e-12] if same_months else []
    same = same_months and set(bad) <= set(ROUND7_ERROR)
    out["reproduces_round7"] = {
        "months_round7": len(mo7),
        "months_round9": len(mo9),
        "same": same,
        "months_that_differ": bad,
        "explained": {str(k): v for k, v in ROUND7_ERROR.items()},
        "max_abs_diff_elsewhere": float(
            max((v for k, v in zip(mo7.tolist(), diff.tolist(), strict=False) if k not in ROUND7_ERROR), default=0.0)
        )
        if same_months
        else None,
        "ann_return": float(x9.mean() * 12) if len(x9) else None,
    }
    ok &= same
    out["passes_plan_check"] = bool(ok)
    return out


def main(stage: str) -> None:
    if stage == "download":
        download(build("nifty"))
        return
    c = load9()
    if stage == "check":
        out = check(c)
        save(OUT9 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if stage == "test":
        if not (OUT9 / "data_check.json").exists():
            raise SystemExit("run and commit the data check first")
        for name, res in test_all(c).items():
            save(OUT9 / f"{name}_test.json", res)
            keys = ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "worst_month")
            print(name, json.dumps({k: res[k] for k in keys}), "passes" if res["passes"] else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main(sys.argv[1])
