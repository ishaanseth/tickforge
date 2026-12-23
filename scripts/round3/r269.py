"""Round 269: the expiry-week unwind of in-the-money stock options before physical settlement
(docs/round269_plan.md), India idea 373.

Five trading days before each monthly stock expiry E, score each F&O stock by its in-the-money call open interest
less its in-the-money put open interest (options expiring at E, in shares) over its 20-day mean shares traded. From the
close of E-4 to the close of E-1, short the n near-month stock futures with the largest score and buy the n with the
most negative score, equal weights. Judged as it is.

Usage: python r269.py qty | read | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import ohlc250
import r10
import r251
import r252
from pit import judge
from r3common import ROOT, save, summarise
from r7 import _date
from r9 import file_for
from r57 import max_pain
from scipy import stats

OUT269 = ROOT / "results" / "round269"
CM = ROOT / "data" / "nsecm" / "cm"
QTY269 = ROOT / "data" / "india" / "cmqty269.npz"
SIG269 = ROOT / "data" / "india" / "signal269.pkl"
RET269 = ROOT / "data" / "india" / "ret269.pkl"
N_TESTS269 = 373  # India idea 373
ALPHA269 = 0.05 / N_TESTS269
FIT269 = (201910, 202012)  # expiry months; physical settlement of every F&O stock from October 2019
TEST269 = (202101, 202611)
GRID = (10, 20)
SIGNAL_LAG = 5  # signal on E-5
ENTRY_LAG = 4  # open at the close of E-4
EXIT_LAG = 1  # close at the close of E-1
VOL_DAYS = 20
MIN_VOL_DAYS = 10
NEAR_DAYS = 3  # calendar days between an option's or future's expiry and E
MIN_MULT = 4
CHECK_MONTHS = 12
CHECK_STOCKS = 40
QTY_FROM = 20160301


# ------------------------------------------------------------------ share quantity


def parse_qty(path: Path) -> dict[str, float]:
    """symbol -> shares traded, EQ series, from one share file of either format."""
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows)]
    ix = {h: i for i, h in enumerate(head)}
    keys = ("TckrSymb", "SctySrs", "TtlTradgVol") if "TckrSymb" in ix else ("SYMBOL", "SERIES", "TOTTRDQTY")
    out: dict[str, float] = {}
    for r in rows:
        if len(r) < len(head) - 1 or r[ix[keys[1]]].strip() != "EQ":
            continue
        try:
            out[r[ix[keys[0]]].strip()] = float(r[ix[keys[2]]])
        except ValueError:
            continue
    return out


def share_qty(dates: np.ndarray, syms: np.ndarray) -> np.ndarray:
    """T x S shares traded on round 250's share panel grid (NaN before QTY_FROM or when absent)."""
    if QTY269.exists():
        z = np.load(QTY269)
        if np.array_equal(z["dates"], dates) and np.array_equal(z["symbols"], syms):
            return np.asarray(z["qty"])
    col = {str(s): j for j, s in enumerate(syms)}
    out = np.full((len(dates), len(syms)), np.nan, dtype=np.float32)
    for t, d in enumerate(dates.tolist()):
        path = CM / f"{d}.zip"
        if d < QTY_FROM or not path.exists():
            continue
        for s, q in parse_qty(path).items():
            j = col.get(s)
            if j is not None:
                out[t, j] = q
    np.savez_compressed(QTY269, dates=dates, symbols=syms, qty=out)
    return out


def mean_qty(qty: np.ndarray, s: int, j: int) -> float:
    """Mean shares traded over the VOL_DAYS days ending on day s, over days with a quantity; NaN with fewer than
    MIN_VOL_DAYS days above zero."""
    w = qty[max(0, s - VOL_DAYS + 1) : s + 1, j].astype(np.float64)
    if int((w > 0).sum()) < MIN_VOL_DAYS:
        return math.nan
    return float(np.nanmean(w))


# ------------------------------------------------------------------ the signal file


@dataclass
class FoDay:
    """One F&O file's stock futures (expiry, close, settle, contracts, open interest) and stock options (expiry,
    strike, is call, open interest), by symbol."""

    fut: dict[str, np.ndarray]
    opt: dict[str, np.ndarray]


def parse269(text: str) -> FoDay:
    lines = text.splitlines()
    if not lines:
        return FoDay({}, {})
    head = lines[0]
    keep = [head] + [x for x in lines[1:] if any(t in x for t in ("OPTSTK", "FUTSTK", ",STO,", ",STF,"))]
    if "INSTRUMENT" in head:
        f = {
            "inst": "INSTRUMENT",
            "sym": "SYMBOL",
            "exp": "EXPIRY_DT",
            "k": "STRIKE_PR",
            "typ": "OPTION_TYP",
            "cl": "CLOSE",
            "st": "SETTLE_PR",
            "n": "CONTRACTS",
            "oi": "OPEN_INT",
            "fut": "FUTSTK",
            "opt": "OPTSTK",
        }
    else:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
             "cl": "ClsPric", "st": "SttlmPric", "n": "TtlTradgVol", "oi": "OpnIntrst", "fut": "STF", "opt": "STO",
             "act": "FininstrmActlXpryDt"}  # fmt: skip
    futs: dict[str, list[list[float]]] = {}
    opts: dict[str, list[list[float]]] = {}
    cache: dict[str, int] = {}
    for r in csv.DictReader(io.StringIO("\n".join(keep))):
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        inst = g.get(f["inst"], "")
        if inst not in (f["fut"], f["opt"]):
            continue
        es = g.get(f.get("act", ""), "") or g[f["exp"]]
        if es not in cache:
            cache[es] = _date(es)
        exp = float(cache[es])
        sym = g[f["sym"]]
        if inst == f["fut"]:
            futs.setdefault(sym, []).append([exp, r10._num(g[f["cl"]]), r10._num(g[f["st"]]), r10._num(g[f["n"]]),
                                             r10._num(g[f["oi"]])])  # fmt: skip
        elif g.get(f["typ"], "") in ("CE", "PE"):
            opts.setdefault(sym, []).append([exp, r10._num(g[f["k"]]), float(g[f["typ"]] == "CE"),
                                             r10._num(g[f["oi"]])])  # fmt: skip
    return FoDay({s: np.array(v) for s, v in futs.items()}, {s: np.array(v) for s, v in opts.items()})


def read_fo(day: int) -> FoDay | None:
    path = file_for(day)
    if path is None:
        return None
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return parse269(z.read(name).decode("utf-8", "replace"))


def near_rows(a: np.ndarray, expiry: int) -> np.ndarray:
    """Rows of a (expiry in column 0) expiring within NEAR_DAYS calendar days of expiry."""
    if not len(a):
        return a
    gap = np.abs(r10._days(a[:, 0]) - r10._days(np.array([float(expiry)]))[0])
    return np.asarray(a[gap <= NEAR_DAYS])


def itm_oi(opts: np.ndarray, ref: float) -> tuple[float, float]:
    """(in-the-money call open interest, in-the-money put open interest) of option rows (expiry, strike, call, oi)."""
    k, call, oi = opts[:, 1], opts[:, 2] > 0, opts[:, 3]
    return float(oi[call & (k < ref)].sum()), float(oi[~call & (k > ref)].sum())


def fut_ref(fut: np.ndarray, expiry: int) -> tuple[float, bool]:
    """(near future's price: close if traded else settle, whether it traded) for the contract expiring at expiry."""
    rows = near_rows(fut, expiry)
    if not len(rows):
        return math.nan, False
    row = rows[0]
    p = row[1] if row[3] > 0 and row[1] > 0 else row[2]
    return (float(p) if p > 0 else math.nan), bool(row[3] > 0)


# ------------------------------------------------------------------ months


@dataclass
class Month269:
    month: int  # yyyymm of the expiry
    expiry: int  # yyyymmdd
    has_file: bool  # an F&O file on E-5
    score: dict[str, float]  # symbol -> (ITM call OI - ITM put OI) / 20-day mean shares traded
    itm_stocks: int  # stocks with a traded near future and in-the-money option open interest
    activity: dict[str, float]  # round 140's score: all option OI over all futures OI
    pain: dict[str, float]  # round 59's max-pain gap on the same day
    ret: dict[str, float]  # symbol -> near future's return from the close of E-4 to the close of E-1
    missing: dict[str, int]  # symbol -> daily returns missing in the hold


def expiries(dates: np.ndarray) -> list[int]:
    """Stock futures expiry dates (round 251's cache) that are trading days."""
    fu = r251.futures()
    have = set(dates.tolist())
    ex = sorted({r[0] for d in fu.values() for rows in d.values() for r in rows})
    return [e for e in ex if e in have]


def signal_day(dates: np.ndarray, syms: np.ndarray, qty: np.ndarray, close: np.ndarray, e: int) -> dict[str, Any]:
    """The score and the screen's two comparison scores on E-5 for the expiry at day index e."""
    s = e - SIGNAL_LAG
    E = int(dates[e])
    fo = read_fo(int(dates[s]))
    out: dict[str, Any] = {"has_file": fo is not None, "score": {}, "itm": 0, "activity": {}, "pain": {}}
    if fo is None:
        return out
    col = {str(x): j for j, x in enumerate(syms)}
    for sym, fut in fo.fut.items():
        f0, traded = fut_ref(fut, E)
        j = col.get(sym)
        if not traded or j is None or sym not in fo.opt:
            continue
        allopt = fo.opt[sym]
        opts = near_rows(allopt, E)
        if not len(opts):
            continue
        ref = float(close[s, j]) if np.isfinite(close[s, j]) and close[s, j] > 0 else f0
        if not math.isfinite(ref):
            continue
        c, p = itm_oi(opts, ref)
        if c + p <= 0:
            continue
        out["itm"] += 1
        v = mean_qty(qty, s, j)
        if not (math.isfinite(v) and v > 0):
            continue
        out["score"][sym] = (c - p) / v
        foi = float(fut[:, 4].sum())
        if foi > 0:
            out["activity"][sym] = float(allopt[:, 3].sum()) / foi
        live = np.unique(opts[opts[:, 3] > 0, 1])
        if math.isfinite(f0) and (live > f0).sum() >= 5 and (live < f0).sum() >= 5:
            out["pain"][sym] = max_pain(opts[:, 1], opts[:, 2], opts[:, 3]) / f0 - 1.0
    return out


def hold_returns(
    fret: np.ndarray, syms: np.ndarray, e: int, names: list[str]
) -> tuple[dict[str, float], dict[str, int]]:
    """Compound daily futures returns over E-3, E-2, E-1 (the close of E-4 to the close of E-1); a missing day counts
    as zero and is counted."""
    col = {str(x): j for j, x in enumerate(syms)}
    ret, miss = {}, {}
    for sym in names:
        j = col[sym]
        seg = fret[e - ENTRY_LAG + 1 : e - EXIT_LAG + 1, j]
        ok = np.isfinite(seg)
        ret[sym] = float(np.prod(1.0 + seg[ok]) - 1.0)
        miss[sym] = int((~ok).sum())
    return ret, miss


def build_months() -> list[Month269]:
    if RET269.exists():
        cached: list[dict[str, Any]] = pickle.loads(RET269.read_bytes())  # noqa: S301 - written by this script
        return [Month269(**d) for d in cached]
    dates, syms, sret = r251.share_returns()
    z = ohlc250.load()
    assert np.array_equal(z["dates"], dates)
    close = z["close"].astype(np.float64)
    qty = share_qty(dates, syms)
    if SIG269.exists():
        sig: dict[int, dict[str, Any]] = pickle.loads(SIG269.read_bytes())  # noqa: S301 - written by this script
    else:
        di = {int(d): i for i, d in enumerate(dates.tolist())}
        sig = {}
        for E in expiries(dates):
            e = di[E]
            if e - SIGNAL_LAG >= 0 and E // 100 >= 201605:
                sig[E] = signal_day(dates, syms, qty, close, e)
                print("signal", E, len(sig[E]["score"]), flush=True)
        SIG269.write_bytes(pickle.dumps(sig))
    fret, traded = r251.futures_returns(dates, syms, sret)
    fu = r251.futures()
    have = np.array([int(d) in fu for d in dates])
    fret, _, _ = r252.fill(dates, fret, traded, sret, have)
    di = {int(d): i for i, d in enumerate(dates.tolist())}
    out = []
    for E, g in sorted(sig.items()):
        e = di[E]
        if e - EXIT_LAG >= len(dates):
            continue
        ret, miss = hold_returns(fret, syms, e, list(g["score"]))
        out.append(Month269(E // 100, E, g["has_file"], g["score"], g["itm"], g["activity"], g["pain"], ret, miss))
    RET269.write_bytes(pickle.dumps([vars(m) for m in out]))  # plain dicts, so the cache loads from any module
    return out


# ------------------------------------------------------------------ the book


def pick(score: dict[str, float], n: int) -> tuple[list[str], list[str]] | None:
    """(longs: the n most negative scores, shorts: the n largest), ties by symbol; None with fewer than 4n."""
    if len(score) < MIN_MULT * n:
        return None
    order = sorted(score, key=lambda s: (-score[s], s))
    return order[-n:], order[:n]


def book(m: Month269, n: int, cost: float) -> tuple[float, float, float] | None:
    """(net, long side, short side) for one expiry, per rupee of each side, each side less one round trip."""
    p = pick({s: v for s, v in m.score.items() if s in m.ret}, n)
    if p is None:
        return None
    lg = float(np.mean([m.ret[s] for s in p[0]])) - cost
    sh = -float(np.mean([m.ret[s] for s in p[1]])) - cost
    return lg + sh, lg, sh


def run(ms: list[Month269], n: int, lo: int, hi: int, scale: float = 1.0) -> dict[str, Any]:
    cost = r251.round_trip(scale)
    months, net, lgs, shs, skipped, missing = [], [], [], [], 0, 0
    for m in ms:
        if not lo <= m.month <= hi:
            continue
        b = book(m, n, cost)
        months.append(m.month)
        if b is None:
            skipped += 1
            b = (0.0, 0.0, 0.0)
        else:
            p = pick({s: v for s, v in m.score.items() if s in m.ret}, n)
            assert p is not None
            missing += sum(m.missing[s] for s in p[0] + p[1])
        net.append(b[0])
        lgs.append(b[1])
        shs.append(b[2])
    mo = np.array(months, dtype=np.int64)
    s = summarise(mo, np.array(net))
    return {**s, "skipped": skipped, "missing_daily_returns": missing,
            "long": summarise(mo, np.array(lgs)), "short": summarise(mo, np.array(shs)),
            "months_up": float(np.mean(np.array(net) > 0)) if net else math.nan,
            "series": [[int(a), float(b)] for a, b in zip(mo, net, strict=True)]}  # fmt: skip


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def rank_corr(ms: list[Month269], other: str, lo: int, hi: int) -> dict[str, float]:
    """Mean and median, over expiries in [lo, hi], of the Spearman correlation of the score with another score."""
    cs = []
    for m in ms:
        if not lo <= m.month <= hi:
            continue
        o = getattr(m, other)
        common = sorted(set(m.score) & set(o))
        if len(common) >= 10:
            cs.append(float(stats.spearmanr([m.score[s] for s in common], [o[s] for s in common])[0]))
    return {"mean": float(np.mean(cs)), "median": float(np.median(cs)), "expiries": len(cs)} if cs else {}


def check(ms: list[Month269]) -> dict[str, Any]:
    fit = [m for m in ms if FIT269[0] <= m.month <= FIT269[1]]
    good = [m for m in fit if m.has_file and len(m.score) >= CHECK_STOCKS]
    return {
        "fit_expiries": len(fit),
        "with_signal_file": sum(m.has_file for m in fit),
        "expiries_ok": len(good),
        "per_expiry": [
            {"expiry": m.expiry, "file": m.has_file, "itm_stocks": m.itm_stocks, "scored": len(m.score)} for m in fit
        ],
        "rule": f"at least {CHECK_MONTHS} fit expiries with an E-5 file and {CHECK_STOCKS}+ scored stocks",
        "passes_plan_check": len(good) >= CHECK_MONTHS,
    }


def main(stage: str) -> None:
    OUT269.mkdir(parents=True, exist_ok=True)
    if stage == "qty":
        dates, syms, _ = r251.share_returns()
        share_qty(dates, syms)
        return
    ms = build_months()
    if stage == "read":
        print(len(ms), "expiries", ms[0].expiry, ms[-1].expiry)
        return
    if stage == "check":
        res = check(ms)
        save(OUT269 / "data_check.json", res)
        print({k: v for k, v in res.items() if k != "per_expiry"})
        return
    if not json.loads((OUT269 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for n in GRID:
            s = run(ms, n, *FIT269, scale=scale)
            rows.append({"n": n, "qualifies": qualifies(s), **s})
            print(stage, n, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], flush=True)
        if stage == "gross":
            save(OUT269 / "gross.json", [{"n": q["n"], "ann_return_before_costs": q["ann_return"], "t_nw": q["t_nw"],
                                          "years_up": q["years_up"], "years": q["years"]} for q in rows])  # fmt: skip
            return
        corr = {"vs_round140_option_activity": rank_corr(ms, "activity", *FIT269),
                "vs_round59_max_pain_gap": rank_corr(ms, "pain", *FIT269)}  # fmt: skip
        best = max((q for q in rows if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        save(OUT269 / "fit.json", {"grid": rows, "rank_correlations": corr, "round_trip": r251.round_trip()})
        save(OUT269 / "frozen.json", {"n": None if best is None else best["n"]})
        print("frozen", None if best is None else best["n"], corr)
    elif stage == "test":
        n = json.loads((OUT269 / "frozen.json").read_text())["n"]
        if n is None:
            raise SystemExit("nothing frozen")
        s = run(ms, n, *TEST269)
        s15 = run(ms, n, *TEST269, scale=1.5)
        s2 = run(ms, n, *TEST269, scale=2.0)
        mo = np.array([a for a, _ in s["series"]])
        x = np.array([b for _, b in s["series"]])
        x15 = np.array([b for _, b in s15["series"]])
        v = judge(mo, x, x15, ALPHA269)
        halves = {"2021_2023": summarise(*_part(mo, x, 202101, 202312)),
                  "2024_2026": summarise(*_part(mo, x, 202401, 202611))}  # fmt: skip
        save(OUT269 / "test.json", {"n": n, **v, "costs_x2": {k: s2[k] for k in ("ann_return", "p_one_sided")},
                                    "halves": halves, "long": s["long"], "short": s["short"],
                                    "months_up": s["months_up"], "skipped": s["skipped"],
                                    "missing_daily_returns": s["missing_daily_returns"]})  # fmt: skip
        save(OUT269 / "test_idea373.json", {"idea": 373, "n": n, "monthly": s["series"]})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "passes")})
    else:
        raise SystemExit(__doc__)


def _part(mo: np.ndarray, x: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    sel = (mo >= lo) & (mo <= hi)
    return mo[sel], x[sel]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
