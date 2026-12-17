"""Round 7 (see docs/round7_plan.md): selling monthly Nifty options, priced from NSE's daily bhavcopy files.

Usage: python r7.py download | fit | freeze | test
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
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from itertools import pairwise, product
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, excess_over_market, qualifies, save, summarise
from r5common import CARRY, Mkt, build, side_costs, to_date, week_ends

DATA7 = ROOT / "data" / "nseopt"
OUT7 = ROOT / "results" / "round7"
OLD_URL = "https://nsearchives.nseindia.com/content/historical/DERIVATIVES/{y}/{mon}/fo{d}{mon}{y}bhav.csv.zip"
NEW_URL = "https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{ymd}_F_0000.csv.zip"
NEW_FROM = 20240708

FIT7 = (200901, 201612)  # expiry months
TEST7 = (201701, 202611)
N_TESTS7 = 47
ALPHA7 = 0.05 / N_TESTS7
BEFORE = 10  # trading days before expiry for the "ten days before" entry

# Per index point, Zerodha's option charges (December 2026).
STT_OPT = 0.0015
NSE_OPT = 0.0003553
STAMP_OPT = 0.00003
SEBI = 10 / 1e7
GST = 0.18
BROKER_PT = 20 / 75  # Rs 20 an order on one lot of 75
SLIP_PCT, SLIP_MIN = 0.01, 0.5


@dataclass(frozen=True)
class Opt:
    expiry: int
    strike: float
    kind: str  # "CE" or "PE"
    close: float


# ------------------------------------------------------------------ reading NSE files


def _date(s: str) -> int:
    s = s.strip()
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%b-%y", "%d/%m/%Y"):
        try:
            d = datetime.strptime(s, fmt)
        except ValueError:
            continue
        return d.year * 10000 + d.month * 100 + d.day
    raise ValueError(f"unknown date {s!r}")


def parse_bhav(text: str) -> list[Opt]:
    """Traded Nifty index options with a positive close, from either bhavcopy format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return []
    keys = {k.strip(): k for k in rows[0]}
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
    out = []
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g[f["inst"]] != f["want"] or g[f["sym"]] != "NIFTY" or g[f["typ"]] not in ("CE", "PE"):
            continue
        try:
            close, traded = float(g[f["cl"]]), float(g[f["n"]] or 0)
        except ValueError:
            continue
        if close > 0 and traded > 0:
            out.append(Opt(_date(g[f["exp"]]), float(g[f["k"]]), g[f["typ"]], close))
    return out


def read_day(d: int, data_dir: Path = DATA7) -> list[Opt] | None:
    path = data_dir / f"{d}.zip"
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return parse_bhav(z.read(name).decode("utf-8", "replace"))


def urls(d: int) -> list[str]:
    dt = datetime.strptime(str(d), "%Y%m%d")
    old = OLD_URL.format(y=dt.year, mon=dt.strftime("%b").upper(), d=dt.strftime("%d"))
    new = NEW_URL.format(ymd=d)
    return [new, old] if d >= NEW_FROM else [old, new]


# ------------------------------------------------------------------ periods


@dataclass
class Period:
    entry: int  # index into nifty.dates
    expiry: int  # index of the expiry day in nifty.dates
    month: int  # yyyymm of the expiry


def periods(m: Mkt, when: str) -> list[Period]:
    exp = [int(e) for e in m.expiry]
    out = []
    for a, b in pairwise(exp):
        entry = a + 1 if when == "after" else b - BEFORE
        if entry < b and entry > 0:
            out.append(Period(entry, b, int(m.dates[b]) // 100))
    return out


def entry_days(m: Mkt) -> list[int]:
    days = {int(m.dates[p.entry]) for w in ("after", "before") for p in periods(m, w)}
    return sorted(d for d in days if FIT7[0] * 100 - 100 <= d <= TEST7[1] * 100 + 31)


def chain(opts: list[Opt], month: int) -> list[Opt]:
    """The monthly contract: the latest expiry in the target month."""
    ex = [o.expiry for o in opts if o.expiry // 100 == month]
    if not ex:
        return []
    last = max(ex)
    return [o for o in opts if o.expiry == last]


def nearest(ch: list[Opt], kind: str, target: float) -> Opt | None:
    legs = [o for o in ch if o.kind == kind]
    return min(legs, key=lambda o: (abs(o.strike - target), o.strike)) if legs else None


def straddle_strike(ch: list[Opt], spot: float) -> tuple[Opt, Opt] | None:
    calls = {o.strike: o for o in ch if o.kind == "CE"}
    puts = {o.strike: o for o in ch if o.kind == "PE"}
    both = sorted(set(calls) & set(puts), key=lambda k: (abs(k - spot), k))
    return (calls[both[0]], puts[both[0]]) if both else None


def intrinsic(o: Opt, s: float) -> float:
    return max(s - o.strike, 0.0) if o.kind == "CE" else max(o.strike - s, 0.0)


def leg_cost(o: Opt, side: str, settle: float, scale: float = 1.0) -> float:
    """Charges in index points for one option leg held to expiry."""
    p = o.close
    fees = (NSE_OPT * p + SEBI * p + BROKER_PT) * (1 + GST)
    slip = max(SLIP_PCT * p, SLIP_MIN)
    if side == "sell":
        return scale * (STT_OPT * p + fees + slip)
    return scale * (STAMP_OPT * p + fees + slip + STT_OPT * intrinsic(o, settle))


def legs_pnl(legs: list[tuple[Opt, str]], settle: float, scale: float = 1.0) -> float:
    out = 0.0
    for o, side in legs:
        sign = 1.0 if side == "sell" else -1.0
        out += sign * (o.close - intrinsic(o, settle)) - leg_cost(o, side, settle, scale)
    return out


# ------------------------------------------------------------------ delta hedge


def ncdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def b76(f: float, k: float, sig: float, t: float) -> tuple[float, float]:
    """(call + put) price and call delta, undiscounted Black-76."""
    if sig <= 0 or t <= 0:
        return abs(f - k), 1.0 if f > k else 0.0
    d1 = (math.log(f / k) + 0.5 * sig * sig * t) / (sig * math.sqrt(t))
    d2 = d1 - sig * math.sqrt(t)
    call = f * ncdf(d1) - k * ncdf(d2)
    put = k * ncdf(-d2) - f * ncdf(-d1)
    return call + put, ncdf(d1)


def implied_vol(price: float, f: float, k: float, t: float) -> float:
    lo, hi = 1e-4, 5.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if b76(f, k, mid, t)[0] > price:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def hedge_pnl(m: Mkt, p: Period, k: float, price: float, every: str, scale: float) -> float:
    """P&L in index points of futures held against a short straddle, re-set at the chosen closes."""
    days = np.arange(p.entry, p.expiry + 1)
    s0 = float(m.close[p.entry])
    t0 = years_between(m, p.entry, p.expiry)
    sig = implied_vol(price, s0 * math.exp(CARRY * t0), k, t0)
    fridays = set(week_ends(m.dates).tolist())
    buy, sell = side_costs("nifty", scale)
    h, pnl = 0.0, 0.0
    for i in days[:-1]:
        i = int(i)
        if i == p.entry or every == "daily" or i in fridays:
            t = years_between(m, i, p.expiry)
            s = float(m.close[i])
            new = 2.0 * b76(s * math.exp(CARRY * t), k, sig, t)[1] - 1.0  # long futures to offset the short delta
            d = new - h
            pnl -= (buy if d > 0 else sell) * abs(d) * s
            h = new
        s, nxt = float(m.close[i]), float(m.close[i + 1])
        pnl += h * (nxt - s) - h * CARRY * s * float(np.nan_to_num(m.caldays[i + 1])) / 365.0
    return pnl


def years_between(m: Mkt, a: int, b: int) -> float:
    return (to_date(int(m.dates[b])) - to_date(int(m.dates[a]))).days / 365.0


# ------------------------------------------------------------------ the six ideas

Book = dict[int, list[Opt]]


@dataclass
class Ctx:
    m: Mkt
    book: Book
    scale: float = 1.0


Rule = Callable[[Ctx, Period, Point], float | None]  # return per rupee of notional; None = no prices


def _setup(c: Ctx, p: Period) -> tuple[list[Opt], float, float] | None:
    opts = c.book.get(int(c.m.dates[p.entry]))
    if opts is None:
        return None
    ch = chain(opts, p.month)
    if not ch:
        return None
    return ch, float(c.m.close[p.entry]), float(c.m.close[p.expiry])


def straddle(c: Ctx, p: Period, q: Point) -> float | None:
    s = _setup(c, p)
    if s is None:
        return None
    ch, spot, settle = s
    pair = straddle_strike(ch, spot)
    if pair is None:
        return None
    return legs_pnl([(pair[0], "sell"), (pair[1], "sell")], settle, c.scale) / spot


def strangle(c: Ctx, p: Period, q: Point, wing: float | None = None) -> float | None:
    s = _setup(c, p)
    if s is None:
        return None
    ch, spot, settle = s
    x = float(q["x"])
    put, call = nearest(ch, "PE", spot * (1 - x)), nearest(ch, "CE", spot * (1 + x))
    if put is None or call is None:
        return None
    legs = [(put, "sell"), (call, "sell")]
    if wing is not None:
        lp, lc = nearest(ch, "PE", spot * (1 - x - wing)), nearest(ch, "CE", spot * (1 + x + wing))
        if lp is None or lc is None or lp.strike >= put.strike or lc.strike <= call.strike:
            return None
        legs += [(lp, "buy"), (lc, "buy")]
    return legs_pnl(legs, settle, c.scale) / spot


def condor(c: Ctx, p: Period, q: Point) -> float | None:
    return strangle(c, p, q, wing=0.03)


def put_write(c: Ctx, p: Period, q: Point) -> float | None:
    s = _setup(c, p)
    if s is None:
        return None
    ch, spot, settle = s
    put = nearest(ch, "PE", spot * (1 - float(q["otm"])))
    return None if put is None else legs_pnl([(put, "sell")], settle, c.scale) / spot


def timed_straddle(c: Ctx, p: Period, q: Point) -> float | None:
    vix = c.m.vix[p.entry]
    past = c.m.rc[p.entry - 19 : p.entry + 1]
    if not np.isfinite(vix) or np.isfinite(past).sum() < 15:
        return None
    realized = float(np.nanstd(past, ddof=1) * math.sqrt(252))
    if vix / 100.0 < float(q["r"]) * realized:
        return 0.0
    return straddle(c, p, q)


def hedged_straddle(c: Ctx, p: Period, q: Point) -> float | None:
    s = _setup(c, p)
    if s is None:
        return None
    ch, spot, settle = s
    pair = straddle_strike(ch, spot)
    if pair is None:
        return None
    opt = legs_pnl([(pair[0], "sell"), (pair[1], "sell")], settle, c.scale)
    hp = hedge_pnl(c.m, p, pair[0].strike, pair[0].close + pair[1].close, str(q["every"]), c.scale)
    return (opt + hp) / spot


def grid(**axes: tuple[object, ...]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


@dataclass
class Idea7:
    grid: list[Point]
    rule: Rule


IDEAS7: dict[str, Idea7] = {
    "straddle": Idea7(grid(when=("after", "before")), straddle),
    "strangle": Idea7(grid(x=(0.03, 0.05), when=("after", "before")), strangle),
    "condor": Idea7(grid(x=(0.03, 0.05), when=("after",)), condor),
    "put_write": Idea7(grid(otm=(0.0, 0.05), when=("after",)), put_write),
    "timed_straddle": Idea7(grid(r=(1.0, 1.2), when=("after",)), timed_straddle),
    "hedged_straddle": Idea7(grid(every=("daily", "friday"), when=("after",)), hedged_straddle),
}
assert len(IDEAS7) == 6
assert sum(len(i.grid) for i in IDEAS7.values()) == 14


def run_rule(c: Ctx, idea: Idea7, q: Point, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """(expiry months, returns, Nifty futures excess over the same periods, periods skipped)."""
    months, r, mk, skipped = [], [], [], 0
    for p in periods(c.m, str(q["when"])):
        if not lo <= p.month <= hi:
            continue
        x = idea.rule(c, p, q)
        if x is None:
            skipped += 1
            continue
        yrs = years_between(c.m, p.entry, p.expiry)
        months.append(p.month)
        r.append(x)
        mk.append(float(c.m.close[p.expiry] / c.m.close[p.entry] - 1.0 - CARRY * yrs))
    return np.array(months, dtype=np.int64), np.array(r), np.array(mk), skipped


def evaluate(c: Ctx, idea: Idea7, q: Point, win: tuple[int, int], beta: float | None = None) -> dict[str, Any]:
    months, r, mk, skipped = run_rule(c, idea, q, *win)
    x, b = excess_over_market(months, r, mk, beta)
    s = summarise(months, x)
    return {**s, "beta": b, "skipped": skipped, "raw_ann_return": float(r.mean() * 12), "monthly": x, "m": months}


def strip(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if k not in ("monthly", "m")}


def fit7(name: str, c: Ctx) -> dict[str, Any]:
    idea = IDEAS7[name]
    rows = []
    for q in idea.grid:
        e = evaluate(c, idea, q, FIT7)
        rows.append({**q, **strip(e), "qualifies": qualifies(e)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {
        "idea": name,
        "fit": list(FIT7),
        "grid_points": len(rows),
        "qualifying": len(good),
        "frozen": frozen,
        "grid": rows,
    }


def passes7(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA7)


def test7(name: str, rule: dict[str, Any], c: Ctx) -> dict[str, Any]:
    idea = IDEAS7[name]
    q = {k: rule[k] for k in rule["params"]}
    main = evaluate(c, idea, q, TEST7, rule["beta"])
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": evaluate(replace(c, scale=2.0), idea, q, TEST7, rule["beta"]),
        "2017_2021": evaluate(c, idea, q, (201701, 202112), rule["beta"]),
        "2022_on": evaluate(c, idea, q, (202201, TEST7[1]), rule["beta"]),
    }
    return {
        "idea": name,
        "rule": q,
        "test": list(TEST7),
        **strip(main),
        "monthly": [[int(a), float(v)] for a, v in zip(main["m"], main["monthly"], strict=True)],
        "bar": ALPHA7,
        "passes": passes7(main),
        "checks": {k: {s: v[s] for s in keep} for k, v in checks.items()},
    }


# ------------------------------------------------------------------ download and main


def download(m: Mkt, data_dir: Path = DATA7) -> None:
    import urllib.error
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    missing = []
    for d in entry_days(m):
        path = data_dir / f"{d}.zip"
        if path.exists():
            continue
        for url in urls(d):
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})  # noqa: S310
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                    body = resp.read()
            except urllib.error.HTTPError:
                continue
            if body[:2] == b"PK":
                path.write_bytes(body)
                break
        else:
            missing.append(d)
        time.sleep(0.25)
    md5 = {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(data_dir.glob("*.zip"))}  # noqa: S324
    save(OUT7 / "source_md5.json", {"files": md5, "missing": missing})
    print("files", len(md5), "missing", len(missing))


def load_ctx() -> Ctx:
    m = build("nifty")
    book: Book = {}
    for d in entry_days(m):
        opts = read_day(d)
        if opts is not None:
            book[d] = opts
    return Ctx(m, book)


def main(stage: str) -> None:
    if stage == "download":
        download(build("nifty"))
        return
    c = load_ctx()
    if stage == "fit":
        for name in IDEAS7:
            out = fit7(name, c)
            save(OUT7 / f"{name}_fit.json", out)
            fz = out["frozen"]
            print(
                name,
                "qualifying",
                out["qualifying"],
                "of",
                out["grid_points"],
                "frozen",
                fz and {k: fz[k] for k in IDEAS7[name].grid[0]},
            )
        return
    if stage == "freeze":
        frozen = {}
        for name, idea in IDEAS7.items():
            fz = json.loads((OUT7 / f"{name}_fit.json").read_text())["frozen"]
            if fz is not None:
                params = list(idea.grid[0])
                frozen[name] = {
                    **{k: fz[k] for k in params},
                    "params": params,
                    "beta": fz["beta"],
                    "fit_sharpe": fz["sharpe"],
                }
        save(OUT7 / "frozen.json", frozen)
        print(json.dumps(frozen, indent=1))
        return
    if stage == "test":
        path = OUT7 / "frozen.json"
        if not path.exists():
            raise SystemExit("no frozen rules: commit results/round7/frozen.json before the test")
        for name, rule in json.loads(path.read_text()).items():
            out = test7(name, rule, c)
            save(OUT7 / f"{name}_test.json", out)
            keys = ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "worst_month")
            print(name, json.dumps({k: out[k] for k in keys}), "passes" if out["passes"] else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main(sys.argv[1])
