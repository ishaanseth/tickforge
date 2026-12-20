"""Round 135: Nifty ETFs bought at a discount, hedged with Nifty futures (docs/round135_plan.md), idea 225.

Each day, EQ securities that track the Nifty (found from their own last 60 days of returns) and close more than k
below their 20-day relative level against the Nifty are bought at the next close and held H days against a short
Nifty futures position of the same value (after Petajisto 2017).

Usage: python r135.py check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build, market, side_costs
from r8 import DATA8, NSE_CASH, SEBI

OUT135 = ROOT / "results" / "round135"
CACHE135 = ROOT / "data" / "india" / "etf135.pkl"
N_TESTS135 = 225  # 224 tests to round 134, 1 idea here
ALPHA135 = 0.05 / N_TESTS135
FIRST135 = 20090601
FIT135 = (201001, 202012)
TEST135 = (202101, 202611)
CLASS_DAYS, CLASS_MIN, MIN_CORR, SLOPE_LO, SLOPE_HI = 60, 55, 0.99, 0.95, 1.05
VALUE_DAYS, MIN_VALUE = 20, 5e6
BAD_GAP, BAD_BLOCK = 0.03, 20
DEV_DAYS, DEV_MIN = 20, 18
GRID135: list[dict[str, Any]] = [{"k": k, "hold": h} for k in (0.0025, 0.005) for h in (1, 5)]
MAX_SKIP = 0.10
GST = 0.18
STAMP_ETF, STT_ETF, SLIP_ETF = 0.00015, 0.00001, 0.0005


def etf_costs(scale: float = 1.0) -> tuple[float, float]:
    """(per rupee bought, per rupee sold) on ETF units."""
    fees = (NSE_CASH + SEBI) * (1 + GST)
    return scale * (STAMP_ETF + fees + SLIP_ETF), scale * (STT_ETF + fees + SLIP_ETF)


def parse_eq(text: str) -> dict[str, tuple[float, float, float]]:
    """EQ securities' (close, previous close, rupees traded), from either share-file format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        f = ("SYMBOL", "SERIES", "CLOSE", "PREVCLOSE", "TOTTRDVAL")
    elif "SctySrs" in keys:
        f = ("TckrSymb", "SctySrs", "ClsPric", "PrvsClsgPric", "TtlTrfVal")
    else:
        raise ValueError("unknown bhavcopy format")
    out = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f[1]) != "EQ":
            continue
        try:
            cl, pv, val = float(g[f[2]]), float(g[f[3]]), float(g[f[4]] or 0)
        except ValueError:
            continue
        if cl > 0 and pv > 0:
            out[g[f[0]]] = (cl, pv, val)
    return out


def load_eq() -> tuple[np.ndarray, dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Share-file days, and per EQ symbol its daily return and rupees traded (NaN / 0 when absent)."""
    if CACHE135.exists():
        out: tuple[np.ndarray, dict[str, np.ndarray], dict[str, np.ndarray]] = pickle.loads(CACHE135.read_bytes())  # noqa: S301
        return out
    files = sorted(p for p in (DATA8 / "cm").glob("*.zip") if int(p.stem) >= FIRST135)
    days = np.array([int(p.stem) for p in files])
    ret: dict[str, np.ndarray] = {}
    val: dict[str, np.ndarray] = {}
    for i, p in enumerate(files):
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            day = parse_eq(z.read(name).decode("utf-8", "replace"))
        for s, (cl, pv, v) in day.items():
            if s not in ret:
                ret[s], val[s] = np.full(len(files), np.nan), np.zeros(len(files))
            ret[s][i], val[s][i] = cl / pv - 1.0, v
    CACHE135.write_bytes(pickle.dumps((days, ret, val)))
    return days, ret, val


def nifty_on(days: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The Nifty's close-to-close return and round 5's long-futures excess return on each share-file day."""
    m = build("nifty")
    fut = market(m)
    at = {int(d): i for i, d in enumerate(m.dates.tolist())}
    rc = np.array([m.rc[at[d]] if d in at else np.nan for d in days.tolist()])
    fx = np.array([fut[at[d]] if d in at else np.nan for d in days.tolist()])
    return rc, fx


def rolling_sum(x: np.ndarray, w: int) -> np.ndarray:
    c = np.r_[0.0, np.cumsum(x)]
    out = np.full(len(x), np.nan)
    out[w - 1 :] = c[w:] - c[:-w]
    return out


def tracker_flags(r: np.ndarray, n: np.ndarray, value: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(tracks the Nifty on day t, day t is valid data) for one security, per the plan."""
    both = np.isfinite(r) & np.isfinite(n)
    bad = both & (np.abs(r - n) > BAD_GAP)
    ok = both & ~bad
    x, y = np.where(ok, n, 0.0), np.where(ok, r, 0.0)
    cnt = rolling_sum(ok.astype(float), CLASS_DAYS)
    sx, sy = rolling_sum(x, CLASS_DAYS), rolling_sum(y, CLASS_DAYS)
    sxx, syy, sxy = rolling_sum(x * x, CLASS_DAYS), rolling_sum(y * y, CLASS_DAYS), rolling_sum(x * y, CLASS_DAYS)
    with np.errstate(invalid="ignore", divide="ignore"):
        vx, vy, cxy = sxx / cnt - (sx / cnt) ** 2, syy / cnt - (sy / cnt) ** 2, sxy / cnt - (sx / cnt) * (sy / cnt)
        corr, slope = cxy / np.sqrt(vx * vy), cxy / vx
    med = np.full(len(r), np.nan)
    if len(r) >= VALUE_DAYS:
        med[VALUE_DAYS - 1 :] = np.median(np.lib.stride_tricks.sliding_window_view(value, VALUE_DAYS), axis=1)
    blocked = np.zeros(len(r), dtype=bool)
    for t in np.flatnonzero(bad).tolist():
        blocked[t : t + BAD_BLOCK + 1] = True
    track = (cnt >= CLASS_MIN) & (corr >= MIN_CORR) & (slope >= SLOPE_LO) & (slope <= SLOPE_HI) & (med >= MIN_VALUE)
    return np.nan_to_num(track).astype(bool) & ~blocked, ok


def deviation(r: np.ndarray, n: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """log R at t less its mean over the last 20 days (valid days only, at least 18)."""
    step = np.where(ok, np.log1p(np.where(ok, r, 0.0)) - np.log1p(np.where(ok, n, 0.0)), 0.0)
    lr = np.cumsum(step)
    cnt = rolling_sum(ok.astype(float), DEV_DAYS)
    s = rolling_sum(np.where(ok, lr, 0.0), DEV_DAYS)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = lr - s / cnt
    d[~(cnt >= DEV_MIN) | ~ok] = np.nan
    out: np.ndarray = d
    return out


def signals(days: np.ndarray, ret: dict[str, np.ndarray], val: dict[str, np.ndarray], n: np.ndarray
            ) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:  # fmt: skip
    """Per tracker-ever symbol: the deviation on days it tracks (NaN otherwise), and its return."""
    dev, rr = {}, {}
    for s, r in ret.items():
        if np.isfinite(r).sum() < CLASS_MIN:
            continue
        track, ok = tracker_flags(r, n, val[s])
        if not track.any():
            continue
        d = deviation(r, n, ok)
        d[~track] = np.nan
        dev[s], rr[s] = d, r
    return dev, rr


def book(dev: dict[str, np.ndarray], rr: dict[str, np.ndarray], fut: np.ndarray, k: float, hold: int,
         scale: float = 1.0) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """Daily net return and the number of open positions, per the plan."""
    eb, es = etf_costs(scale)
    fb, fs = side_costs("nifty", scale)
    n_days = len(fut)
    exit_at: dict[str, int] = {}
    net, held = np.zeros(n_days), np.zeros(n_days)
    for j in range(1, n_days):
        # positions open over (j - 1, j]
        open_now = [s for s, e in exit_at.items() if e >= j]
        if open_now:
            g = [(0.0 if not math.isfinite(rr[s][j]) else rr[s][j]) - (0.0 if not math.isfinite(fut[j]) else fut[j])
                 for s in open_now]  # fmt: skip
            closing = sum(1 for s in open_now if exit_at[s] == j)
            net[j] = float(np.mean(g)) - closing * (es + fb) / len(open_now)
            held[j] = len(open_now)
        for s in [s for s, e in exit_at.items() if e <= j]:
            del exit_at[s]
        # signals read at the close of j - 1 enter at the close of j
        t = j - 1
        cheap = [s for s, d in dev.items() if math.isfinite(d[t]) and d[t] < -k]
        opening = [s for s in cheap if s not in exit_at]
        for s in cheap:
            exit_at[s] = max(exit_at.get(s, 0), j + hold)
        if opening:
            n_open = len(exit_at)
            net[j] -= len(opening) * (eb + fs) / n_open
    return net, held


def monthly(days: np.ndarray, x: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    mo = days // 100
    ms = [m for m in np.unique(mo).tolist() if lo <= m <= hi]
    return np.array(ms, dtype=np.int64), np.array([float(x[mo == m].sum()) for m in ms])


def main(stage: str) -> None:
    OUT135.mkdir(parents=True, exist_ok=True)
    days, ret, val = load_eq()
    n, fut = nifty_on(days)
    dev, rr = signals(days, ret, val, n)
    mo = days // 100
    fitd = (mo >= FIT135[0]) & (mo <= FIT135[1])
    if stage == "check":
        trackers = np.array([sum(1 for d in dev.values() if math.isfinite(d[t])) for t in range(len(days))])
        _, held = book(dev, rr, fut, 0.0025, 5)
        months = sorted({int(m) for m in mo[fitd].tolist()})
        with_pos = [m for m in months if (held[mo == m] > 0).any()]
        res: dict[str, Any] = {
            "fit_days": int(fitd.sum()),
            "share_days_with_tracker": float((trackers[fitd] > 0).mean()),
            "median_trackers": float(np.median(trackers[fitd])),
            "symbols_ever": sorted(dev),
            "fit_months": len(months),
            "share_months_with_position": len(with_pos) / len(months),
        }
        res["passes_plan_check"] = bool(res["share_days_with_tracker"] >= 0.9
                                        and res["share_months_with_position"] >= 0.9)  # fmt: skip
        save(OUT135 / "data_check.json", res)
        print(json.dumps(res))
        return
    if not json.loads((OUT135 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    _, mk = monthly(days, np.nan_to_num(fut), *FIT135)
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID135:
            x, held = book(dev, rr, fut, g["k"], g["hold"], scale)
            m, xm = monthly(days, x, *FIT135)
            skip = float(np.mean([not (held[mo == q] > 0).any() for q in m.tolist()]))
            xb, beta = excess_over_market(m, xm, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(skip, 3))
        if stage == "gross":
            save(OUT135 / "gross.json", rows)
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        save(OUT135 / "fit.json", {"grid": rows})
        save(OUT135 / "frozen.json", {"etf_discount": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else {k: best[k] for k in ("k", "hold", "sharpe", "t_nw")})
        return
    if stage == "test":
        rule = json.loads((OUT135 / "frozen.json").read_text())["etf_discount"]
        if rule is None:
            raise SystemExit("nothing frozen")
        k, h, beta = float(rule["k"]), int(rule["hold"]), float(rule["beta"])
        tm, tk = monthly(days, np.nan_to_num(fut), *TEST135)
        out: dict[str, Any] = {"rule": {"k": k, "hold": h}, "beta": beta}
        by_scale: dict[float, np.ndarray] = {}
        for scale in (1.0, 1.5, 2.0):
            x, _ = book(dev, rr, fut, k, h, scale)
            m, xm = monthly(days, x, *TEST135)
            by_scale[scale] = excess_over_market(m, xm, tk, beta)[0]
        out.update(judge(tm, by_scale[1.0], by_scale[1.5], ALPHA135))
        out["double_costs"] = summarise(tm, by_scale[2.0])
        out["monthly"] = [[int(a), float(b)] for a, b in zip(tm, by_scale[1.0], strict=True)]
        save(OUT135 / "test.json", out)
        print({q: out[q] for q in ("ann_return", "sharpe", "p_one_sided", "years_up", "years")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
