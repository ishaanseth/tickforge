"""Round 265: Nifty option skew and the next day's index move (docs/round265_plan.md).

python r265.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import r255
import r262
from pit import judge
from r3common import ROOT, monthly, qualifies, save, summarise
from r7 import ncdf

OUT265 = ROOT / "results" / "round265"
CACHE265 = ROOT / "data" / "india" / "skew265.pkl"
N_TESTS265 = 370
BAR265 = 0.05 / N_TESTS265
RATE = 0.065
PUT_K, CALL_K, K_TOL = 0.97, 1.03, 0.01
WIN, MIN_OBS, Z = 60, 40, 1.0
SLIP = 0.0002
MIN_LEFT = 2


def b76_price(s: float, k: float, sig: float, t: float, call: bool) -> float:
    """Black-76 on spot: forward s e^{rt}, discounted by e^{-rt}."""
    f, disc = s * math.exp(RATE * t), math.exp(-RATE * t)
    d1 = (math.log(f / k) + 0.5 * sig * sig * t) / (sig * math.sqrt(t))
    d2 = d1 - sig * math.sqrt(t)
    if call:
        return disc * (f * ncdf(d1) - k * ncdf(d2))
    return disc * (k * ncdf(-d2) - f * ncdf(-d1))


def iv(price: float, s: float, k: float, t: float, call: bool) -> float:
    """Implied volatility by bisection on [0.0001, 5]; NaN when the price is outside the model's range."""
    lo, hi = 1e-4, 5.0
    if not (price > 0 and t > 0) or not (b76_price(s, k, lo, t, call) < price < b76_price(s, k, hi, t, call)):
        return float("nan")
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if b76_price(s, k, mid, t, call) > price:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def year_frac(d: int, e: int) -> float:
    a, b = date(d // 10000, d // 100 % 100, d % 100), date(e // 10000, e // 100 % 100, e % 100)
    return ((b - a).days + 15.0 / (24 * 60)) / 365.0


def pick_expiry(d: int, exps: list[int], cal: np.ndarray) -> list[int]:
    """Expiries to try for day d, in order: the nearest with >= MIN_LEFT trading days left, else the one after."""
    after = [e for e in exps if e >= d]
    if not after:
        return []
    last = int(cal[-1])

    def left(e: int) -> int:
        return MIN_LEFT if e > last else int(((cal > d) & (cal <= e)).sum())

    if left(after[0]) >= MIN_LEFT:
        return [after[0]]
    return after[1:2]


def nearest_leg(quotes: pd.DataFrame, s: float, target: float, ot: str) -> tuple[float, float] | None:
    """(strike, price) of the strike nearest target*s with a quote, within K_TOL*s of the target."""
    q = quotes[quotes["option_type"] == ot]
    if q.empty:
        return None
    gap = np.abs(q["strike"].to_numpy(dtype=float) - target * s)
    i = int(np.argmin(gap))
    if gap[i] > K_TOL * s:
        return None
    return float(q["strike"].iloc[i]), float(q["close"].iloc[i])


def skew_table() -> pd.DataFrame:
    """Per trading day: spot at 15:14 (signal) and 15:15 (trade), expiry, strikes, IVs and skew."""
    if CACHE265.exists():
        cached: pd.DataFrame = pd.read_pickle(CACHE265)  # noqa: S301 (our own cache)
        return cached
    ix = pd.read_parquet(r262.HF / "index" / "NIFTY.parquet", columns=["timestamp", "close", "trading_day"])
    ix["d"], ix["t"] = r262.day_int(ix["trading_day"]), r262.hhmm(ix["timestamp"])
    ix = ix.sort_values("timestamp")
    s1515 = ix[ix["t"] == 1515].groupby("d")["close"].last()
    s1514 = ix[(ix["t"] >= 1500) & (ix["t"] <= 1514)].groupby("d")["close"].last()
    cal = np.array(sorted(int(d) for d in s1515.index if d in s1514.index), dtype=np.int64)
    files = sorted((r262.HF / "options" / "NIFTY").glob("*.parquet"))
    exps = [int(f.stem.replace("-", "")) for f in files]
    quotes: dict[int, dict[int, pd.DataFrame]] = {}
    for f, e in zip(files, exps, strict=True):
        o = pd.read_parquet(f, columns=["timestamp", "close", "trading_day", "strike", "option_type"])
        o["d"] = r262.day_int(o["trading_day"])
        o = o.assign(t=r262.hhmm(o["timestamp"]))
        o = o[(o["d"] <= e) & (o["t"] >= 1500) & (o["t"] <= 1514)].sort_values("timestamp")
        last = o.groupby(["d", "strike", "option_type"])["close"].last().reset_index()
        quotes[e] = {int(d): g for d, g in last.groupby("d")}
    rows: list[dict[str, Any]] = []
    for d in cal:
        d = int(d)
        s = float(s1514.loc[d])
        row: dict[str, Any] = {"d": d, "s1514": s, "s1515": float(s1515.loc[d]), "expiry": np.nan, "kp": np.nan,
                               "kc": np.nan, "iv_p": np.nan, "iv_c": np.nan}  # fmt: skip
        for e in pick_expiry(d, exps, cal):
            q = quotes.get(e, {}).get(d)
            row["expiry"] = e
            if q is None:
                continue
            t = year_frac(d, e)
            put, call = nearest_leg(q, s, PUT_K, "PE"), nearest_leg(q, s, CALL_K, "CE")
            if put is not None:
                row["kp"], row["iv_p"] = put[0], iv(put[1], s, put[0], t, call=False)
            if call is not None:
                row["kc"], row["iv_c"] = call[0], iv(call[1], s, call[0], t, call=True)
        rows.append(row)
    out = pd.DataFrame(rows).set_index("d")
    out["skew"] = out["iv_p"] - out["iv_c"]
    pd.to_pickle(out, CACHE265)
    return out


def zscore(skew: pd.Series) -> pd.Series:
    roll = skew.rolling(WIN, min_periods=MIN_OBS)
    return (skew - roll.mean()) / roll.std()


def positions(z: pd.Series, paper: bool) -> np.ndarray:
    zz = z.to_numpy(dtype=float)
    pos = np.where(zz > Z, -1.0, np.where(zz < -Z, 1.0, 0.0))  # NaN compares False: flat
    return pos if paper else -pos


def daily(tab: pd.DataFrame, paper: bool, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Returns dated to t + 1 for the position set at t's 15:15 close; costs at each change of position."""
    pos = positions(zscore(tab["skew"]), paper)
    px = tab["s1515"].to_numpy(dtype=float)
    ret = px[1:] / px[:-1] - 1.0
    prev = np.concatenate([[0.0], pos[:-1]])
    side = 0.0 if gross else r255.round_trip(SLIP, scale) / 2.0
    r = pos[:-1] * ret - np.abs(pos - prev)[:-1] * side
    return tab.index.to_numpy(dtype=np.int64)[1:], np.asarray(r, dtype=np.float64)


def main(stage: str) -> None:
    OUT265.mkdir(parents=True, exist_ok=True)
    tab = skew_table()
    fit = tab[(tab.index >= r262.FIT262[0]) & (tab.index <= r262.FIT262[1])]
    if stage == "check":
        ok = np.isfinite(fit["iv_p"]) & np.isfinite(fit["iv_c"])
        z = zscore(tab["skew"]).loc[fit.index]
        res = {"days": len(fit), "both_priced": int(ok.sum()), "share": float(ok.mean()), "ok": bool(ok.mean() >= 0.9),
               "put_priced": float(np.isfinite(fit["iv_p"]).mean()),
               "call_priced": float(np.isfinite(fit["iv_c"]).mean()),
               "median_iv_put": float(fit["iv_p"].median()), "median_iv_call": float(fit["iv_c"].median()),
               "median_skew": float(fit["skew"].median()), "share_z_above_1": float((z > Z).mean()),
               "share_z_below_minus_1": float((z < -Z).mean())}  # fmt: skip
        save(OUT265 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    if not json.loads((OUT265 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        grid = []
        for paper in (True, False):
            d, r = daily(tab, paper, gross=stage == "gross")
            m, x = monthly(d, r, *r262.FIT262)
            st = summarise(m, x)
            grid.append({"direction": "paper" if paper else "reverse", **st, "qualifies": qualifies(st)})
            print(stage, grid[-1]["direction"], round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"],
                  st["years"], qualifies(st))  # fmt: skip
        if stage == "gross":
            save(OUT265 / "gross.json", [{"direction": g["direction"], "ann_return_before_costs": g["ann_return"],
                                          "t_nw": g["t_nw"], "years_up": g["years_up"]} for g in grid])  # fmt: skip
            return
        q = [g for g in grid if g["qualifies"]]
        frozen = max(q, key=lambda g: g["sharpe"])["direction"] if q else "none qualified"
        save(OUT265 / "fit.json", {"grid": grid})
        save(OUT265 / "frozen.json", {"direction": frozen})
        print("frozen", frozen)
        return
    frozen = json.loads((OUT265 / "frozen.json").read_text())["direction"]
    if frozen == "none qualified":
        print("nothing to test")
        return
    paper = frozen == "paper"
    d, r = daily(tab, paper)
    _, r15 = daily(tab, paper, scale=1.5)
    m, x = monthly(d, r, *r262.TEST262)
    _, x15 = monthly(d, r15, *r262.TEST262)
    out = {**judge(m, x, x15, BAR265), "direction": frozen,
           "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
    save(OUT265 / "test_skew.json", out)
    print("test", frozen, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"], out["passes"])


if __name__ == "__main__":
    main(sys.argv[1])
