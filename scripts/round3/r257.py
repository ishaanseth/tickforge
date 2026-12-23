"""Round 257: Connors RSI(2) and Supertrend on every stock future (docs/round257_plan.md), ideas 353 and 354.

Usage: python r257.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import ohlc250
import pandas as pd
import r250
import r251
import r252
from pit import judge
from r3common import ROOT, save, summarise
from r5common import build, market

OUT257 = ROOT / "results" / "round257"
N_TESTS257 = 354  # 352 tests to round 256, 2 ideas here
ALPHA257 = 0.05 / N_TESTS257
FIT257 = (201607, 202012)
TEST257 = (202101, 202611)
IDEAS = ("rsi2", "supertrend")


def wilder(x: np.ndarray, n: int) -> np.ndarray:
    """Wilder's smoothing down each column, skipping missing values (they keep the last value)."""
    out = np.full(x.shape, np.nan)
    a = 1.0 / n
    cur = np.full(x.shape[1], np.nan)
    for t in range(len(x)):
        v = x[t]
        ok = np.isfinite(v)
        start = ok & ~np.isfinite(cur)
        cur[start] = v[start]
        upd = ok & ~start
        cur[upd] = (1 - a) * cur[upd] + a * v[upd]
        out[t] = cur
    return out


def prices() -> dict[str, Any]:
    z = ohlc250.load()
    dates, syms, sret = r251.share_returns()
    c = z["close"].astype(np.float64)
    have = np.isfinite(c)
    p = np.cumprod(1.0 + np.nan_to_num(sret), axis=0)
    p = np.where(have, p, np.nan)
    f = p / c
    return {"dates": dates, "syms": syms, "sret": sret, "c": p, "h": z["high"] * f, "l": z["low"] * f}


def rsi2_positions(c: np.ndarray) -> np.ndarray:
    d = np.diff(c, axis=0, prepend=np.nan)
    up, dn = wilder(np.where(np.isfinite(d), np.clip(d, 0, None), np.nan), 2), wilder(
        np.where(np.isfinite(d), np.clip(-d, 0, None), np.nan), 2)  # fmt: skip
    with np.errstate(divide="ignore", invalid="ignore"):
        r2 = 100.0 - 100.0 / (1.0 + up / dn)
    r2 = np.where(dn == 0, 100.0, r2)
    s200 = pd.DataFrame(c).rolling(200, min_periods=190).mean().to_numpy()
    s5 = pd.DataFrame(c).rolling(5).mean().to_numpy()
    pos = np.zeros(c.shape)
    cur = np.zeros(c.shape[1])
    for t in range(len(c)):
        ok = np.isfinite(c[t]) & np.isfinite(s200[t]) & np.isfinite(s5[t]) & np.isfinite(r2[t])
        cur[~ok] = 0.0
        ex = ok & (((cur > 0) & (c[t] > s5[t])) | ((cur < 0) & (c[t] < s5[t])))
        cur[ex] = 0.0
        flat = ok & (cur == 0)
        cur[flat & (r2[t] < 10) & (c[t] > s200[t])] = 1.0
        cur[flat & (r2[t] > 90) & (c[t] < s200[t])] = -1.0
        pos[t] = cur
    return pos


def supertrend_positions(h: np.ndarray, low: np.ndarray, c: np.ndarray, n: int = 10, k: float = 3.0) -> np.ndarray:
    pc = np.vstack([np.full((1, c.shape[1]), np.nan), c[:-1]])
    tr = np.nanmax(np.stack([h - low, np.abs(h - pc), np.abs(low - pc)]), axis=0)
    tr = np.where(np.isfinite(c), tr, np.nan)
    atr = wilder(tr, n)
    mid = (h + low) / 2.0
    ub, lb = mid + k * atr, mid - k * atr
    fu, fl = ub[0].copy(), lb[0].copy()
    trend = np.ones(c.shape[1])
    seen = np.zeros(c.shape[1])
    pos = np.zeros(c.shape)
    lastc = np.full(c.shape[1], np.nan)
    for t in range(len(c)):
        ok = np.isfinite(c[t]) & np.isfinite(ub[t])
        nfu = np.where(ok & ((ub[t] < fu) | (lastc > fu) | ~np.isfinite(fu)), ub[t], fu)
        nfl = np.where(ok & ((lb[t] > fl) | (lastc < fl) | ~np.isfinite(fl)), lb[t], fl)
        fu, fl = np.where(ok, nfu, fu), np.where(ok, nfl, fl)
        trend = np.where(ok & (trend < 0) & (c[t] > fu), 1.0, trend)
        trend = np.where(ok & (trend > 0) & (c[t] < fl), -1.0, trend)
        seen += ok
        pos[t] = np.where(ok & (seen > n), trend, 0.0)
        lastc = np.where(ok, c[t], lastc)
    return pos


def book(pos: np.ndarray, traded: np.ndarray, fret: np.ndarray, scale: float = 1.0,
         gross: bool = False) -> np.ndarray:  # fmt: skip
    """Daily return: chosen at close t among shares with a future, taken at close t + 1, equal capital per position."""
    p = np.where(traded, pos, 0.0)
    w = np.vstack([np.zeros((2, p.shape[1])), p[:-2]])  # held over day k: chosen at close k - 2
    half = 0.0 if gross else r251.round_trip(scale) / 2.0
    n = (w != 0).sum(axis=1)
    pnl = np.nansum(w * np.nan_to_num(fret), axis=1)
    changes = np.abs(np.diff(w, axis=0, prepend=np.zeros((1, w.shape[1])))).sum(axis=1)
    # changes made at close k - 1 are charged on day k - 1
    cost = np.r_[changes[1:], 0.0] * half
    nn = np.maximum(np.maximum(n, np.r_[n[1:], 0]), 1)
    out: np.ndarray = np.where(n > 0, pnl / np.maximum(n, 1), 0.0) - cost / nn
    return out


def market_monthly(dates: np.ndarray, lo: int, hi: int) -> dict[int, float]:
    m = build("nifty")
    mk = dict(zip(m.dates.astype(int).tolist(), np.nan_to_num(market(m)).tolist(), strict=True))
    x = np.array([mk.get(int(d), 0.0) for d in dates])
    mm, v = r250.monthly(dates, x, lo, hi)
    return dict(zip(mm.tolist(), v.tolist(), strict=True))


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def main(stage: str) -> None:
    OUT257.mkdir(parents=True, exist_ok=True)
    px = prices()
    dates = px["dates"]
    fret, traded = r251.futures_returns(dates, px["syms"], px["sret"])
    fu = r251.futures()
    have = np.array([int(d) in fu for d in dates])
    fret, traded, _ = r252.fill(dates, fret, traded, px["sret"], have)
    s200 = pd.DataFrame(px["c"]).rolling(200, min_periods=190).mean().to_numpy()
    fit = (dates // 100 >= FIT257[0]) & (dates // 100 <= FIT257[1])
    if stage == "check":
        per = (traded & np.isfinite(s200)).sum(axis=1)
        share = float((per[fit] >= 80).mean())
        res = {"fit_days": int(fit.sum()), "share_days_80": share, "median": float(np.median(per[fit])),
               "ok": share >= 0.9}  # fmt: skip
        save(OUT257 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT257 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    pos = {"rsi2": rsi2_positions(px["c"]), "supertrend": supertrend_positions(px["h"], px["l"], px["c"])}
    if stage in ("fit", "gross"):
        mk = market_monthly(dates, *FIT257)
        rows = []
        for k in IDEAS:
            m, x = r250.monthly(dates, book(pos[k], traded, fret, gross=stage == "gross"), *FIT257)
            nm = np.array([mk[int(v)] for v in m])
            beta = float(np.cov(x, nm)[0, 1] / np.var(nm, ddof=1))
            s = summarise(m, x - beta * nm)
            rows.append({"idea": k, **s, "beta": beta, "qualifies": qualifies(s)})
            print(stage, k, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "beta", round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT257 / "gross.json", [{"idea": q["idea"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in rows])  # fmt: skip
            return
        save(OUT257 / "fit.json", {"grid": rows})
        save(OUT257 / "frozen.json", {q["idea"]: (q["beta"] if q["qualifies"] else None) for q in rows})
    elif stage == "test":
        frozen = json.loads((OUT257 / "frozen.json").read_text())
        mk = market_monthly(dates, *TEST257)
        out = {}
        for k, beta in frozen.items():
            if beta is None:
                continue
            m, x = r250.monthly(dates, book(pos[k], traded, fret), *TEST257)
            _, x15 = r250.monthly(dates, book(pos[k], traded, fret, 1.5), *TEST257)
            nm = np.array([mk[int(v)] for v in m])
            v = judge(m, x - beta * nm, x15 - beta * nm, ALPHA257)
            out[k] = {"beta": beta, **v}
            print(k, {z: v[z] for z in ("ann_return", "sharpe", "p_one_sided", "passes")})
        if not out:
            raise SystemExit("nothing frozen")
        save(OUT257 / "test.json", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
