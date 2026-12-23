"""Round 256: four retail swing-trading indicators on the Nifty future (docs/round256_plan.md), ideas 349 to 352.

Usage: python r256.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import pandas as pd
import r255
from pit import judge
from r3common import ROOT, monthly, save, summarise
from r5common import Mkt, build, close_to_close, from_close, market

OUT256 = ROOT / "results" / "round256"
N_TESTS256 = 352  # 348 tests to round 255, 4 ideas here
ALPHA256 = 0.05 / N_TESTS256
FIT256 = (200801, 202012)
TEST256 = (202101, 202611)
IDEAS = ("supertrend", "ema_9_21", "macd", "rsi2")


def ema(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(span=n, adjust=False).mean()


def wilder(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(alpha=1.0 / n, adjust=False).mean()


def supertrend(h: pd.Series, low: pd.Series, c: pd.Series, n: int = 10, k: float = 3.0) -> np.ndarray:
    tr = pd.concat([h - low, (h - c.shift(1)).abs(), (low - c.shift(1)).abs()], axis=1).max(axis=1)
    atr = wilder(tr, n).to_numpy()
    mid = ((h + low) / 2.0).to_numpy()
    up_b, lo_b = mid + k * atr, mid - k * atr
    cc = c.to_numpy()
    fu, fl = up_b.copy(), lo_b.copy()
    trend = np.zeros(len(cc))
    for t in range(1, len(cc)):
        fu[t] = up_b[t] if (up_b[t] < fu[t - 1] or cc[t - 1] > fu[t - 1]) else fu[t - 1]
        fl[t] = lo_b[t] if (lo_b[t] > fl[t - 1] or cc[t - 1] < fl[t - 1]) else fl[t - 1]
        prev = trend[t - 1] if trend[t - 1] != 0 else 1.0
        if prev < 0 and cc[t] > fu[t]:
            trend[t] = 1.0
        elif prev > 0 and cc[t] < fl[t]:
            trend[t] = -1.0
        else:
            trend[t] = prev
    trend[: n + 1] = np.nan
    return trend


def rsi(c: pd.Series, n: int) -> pd.Series:
    d = c.diff()
    up, dn = wilder(d.clip(lower=0), n), wilder((-d).clip(lower=0), n)
    return 100.0 - 100.0 / (1.0 + up / dn.replace(0.0, np.nan))


def connors(c: pd.Series) -> np.ndarray:
    r2, s200, s5 = rsi(c, 2).to_numpy(), c.rolling(200).mean().to_numpy(), c.rolling(5).mean().to_numpy()
    cc = c.to_numpy()
    pos = np.full(len(cc), np.nan)
    cur = 0.0
    for t in range(len(cc)):
        if not (np.isfinite(s200[t]) and np.isfinite(r2[t]) and np.isfinite(s5[t])):
            continue
        if (cur > 0 and cc[t] > s5[t]) or (cur < 0 and cc[t] < s5[t]):
            cur = 0.0
        if cur == 0.0:
            if r2[t] < 10 and cc[t] > s200[t]:
                cur = 1.0
            elif r2[t] > 90 and cc[t] < s200[t]:
                cur = -1.0
        pos[t] = cur
    return pos


def signals(m: Mkt) -> dict[str, np.ndarray]:
    """Each idea's position chosen at each close (NaN before it can be computed)."""
    hl = r255.load("nifty").set_index("day")
    days = pd.Index(m.dates.astype(int))
    h, low = hl["h"].reindex(days), hl["l"].reindex(days)
    c = pd.Series(m.close, index=days)
    h, low = h.fillna(c), low.fillna(c)
    e9, e21 = ema(c, 9), ema(c, 21)
    macd = ema(c, 12) - ema(c, 26)
    out = {
        "supertrend": supertrend(h, low, c),
        "ema_9_21": np.where(e9 > e21, 1.0, -1.0),
        "macd": np.where(macd > ema(macd, 9), 1.0, -1.0),
        "rsi2": connors(c),
    }
    for k in ("ema_9_21", "macd"):
        out[k][:60] = np.nan
    return out


def daily(m: Mkt, pos: np.ndarray) -> np.ndarray:
    """Chosen at close t, traded at close t + 1, held over the days after."""
    out: np.ndarray = close_to_close(m, from_close(from_close(pos)))
    return out


def judged(m: Mkt, r: np.ndarray, lo: int, hi: int, beta: float | None) -> tuple[np.ndarray, np.ndarray, float]:
    ok = np.isfinite(r)
    mm, x = monthly(m.dates[ok], r[ok], lo * 100 + 1, hi * 100 + 31)
    _, mk = monthly(m.dates[ok], market(m)[ok], lo * 100 + 1, hi * 100 + 31)
    if beta is None:
        beta = float(np.cov(x, mk)[0, 1] / np.var(mk, ddof=1))
    return mm, x - beta * mk, beta


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def main(stage: str) -> None:
    OUT256.mkdir(parents=True, exist_ok=True)
    m = build("nifty")
    sig = signals(m)
    if stage == "check":
        hl = r255.load("nifty").set_index("day")
        fit = (m.dates // 100 >= FIT256[0]) & (m.dates // 100 <= FIT256[1])
        have = pd.Index(m.dates.astype(int)).isin(hl.dropna(subset=["h", "l"]).index)
        share = float((have & np.isfinite(m.close))[fit].mean())
        res = {"fit_days": int(fit.sum()), "share_with_ohlc": share, "ok": share >= 0.95}
        save(OUT256 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT256 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        mm = replace(m, cost_scale=0.0) if stage == "gross" else m
        rows = []
        for k in IDEAS:
            mo, x, beta = judged(mm, daily(mm, sig[k]), *FIT256, None)
            s = summarise(mo, x)
            rows.append({"idea": k, **s, "beta": beta, "qualifies": qualifies(s)})
            print(stage, k, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], "beta",
                  round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT256 / "gross.json", [{"idea": q["idea"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in rows])  # fmt: skip
            return
        save(OUT256 / "fit.json", {"grid": rows})
        save(OUT256 / "frozen.json", {q["idea"]: (q["beta"] if q["qualifies"] else None) for q in rows})
        print("frozen", {q["idea"]: q["qualifies"] for q in rows})
    elif stage == "test":
        frozen = json.loads((OUT256 / "frozen.json").read_text())
        out = {}
        for k, beta in frozen.items():
            if beta is None:
                continue
            mo, x, _ = judged(m, daily(m, sig[k]), *TEST256, beta)
            m15 = replace(m, cost_scale=1.5)
            _, x15, _ = judged(m15, daily(m15, sig[k]), *TEST256, beta)
            v = judge(mo, x, x15, ALPHA256)
            out[k] = {"beta": beta, **v}
            print(k, {z: v[z] for z in ("ann_return", "sharpe", "p_one_sided", "passes")})
        if not out:
            raise SystemExit("nothing frozen")
        save(OUT256 / "test.json", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
