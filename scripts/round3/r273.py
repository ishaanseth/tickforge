"""Round 273: retail lottery demand in stock options as a weekly Nifty tilt (docs/round273_plan.md), idea 378.

Each week, the share of all stock-option premium turnover that is in calls struck more than 10% above the share's
nearest future with a premium under 1% of it, z-scored on the previous 52 weeks. Contrarian: short the Nifty future
when z > 1, long when z < -1 (or the reverse, "follow"). Read at the week's last close, traded at the next close.

Usage: python r273.py check | fit | gross | test
"""

from __future__ import annotations

import io
import json
import math
import pickle
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pit import judge
from r3common import ROOT, excess_over_market, monthly, qualifies, save, summarise
from r5common import Mkt, build, close_to_close, market, side_costs, week_ends
from r9 import DATA9, file_for

OUT273 = ROOT / "results" / "round273"
CACHE273 = DATA9 / "lottery273.pkl"
N_TESTS273 = 378
BAR273 = 0.05 / N_TESTS273
FIT273 = (20160701, 20201231)
TEST273 = (20210101, 20261130)
FIRST273 = 20160502
OTM, CHEAP = 1.10, 0.01
LOOKBACK, MIN_HISTORY, Z_EDGE = 52, 26, 1.0
MIN_DAYS = 3
MIN_SHARE_WEEKS = 0.90
GRID273 = ("contrarian", "follow")

OLD = {"INSTRUMENT": "inst", "SYMBOL": "sym", "EXPIRY_DT": "exp", "STRIKE_PR": "k", "OPTION_TYP": "typ",
       "CLOSE": "close", "CONTRACTS": "n", "VAL_INLAKH": "value"}  # fmt: skip
NEW = {"FinInstrmTp": "inst", "TckrSymb": "sym", "XpryDt": "exp", "StrkPric": "k", "OptnTp": "typ",
       "ClsPric": "close", "TtlTradgVol": "n", "TtlTrfVal": "value"}  # fmt: skip
KIND = {"OPTSTK": "opt", "STO": "opt", "FUTSTK": "fut", "STF": "fut"}


# ------------------------------------------------------------------ the measure


def normalise(raw: pd.DataFrame) -> pd.DataFrame:
    """Stock options and stock futures from either bhavcopy format: inst (opt/fut), sym, exp, k, typ, close, n, value
    (value in rupees, notional)."""
    raw.columns = [str(c).strip() for c in raw.columns]
    if "INSTRUMENT" in raw.columns:
        f, scale = OLD, 1e5
    elif "FinInstrmTp" in raw.columns:
        f, scale = NEW, 1.0
    else:
        raise ValueError("unknown bhavcopy format")
    df = raw[list(f)].rename(columns=f)
    df["inst"] = df["inst"].astype(str).str.strip().map(KIND)
    df = df[df["inst"].notna()].copy()
    df["sym"] = df["sym"].astype(str).str.strip()
    df["typ"] = df["typ"].astype(str).str.strip()
    df["exp"] = pd.to_datetime(df["exp"].astype(str).str.strip(), format="mixed", dayfirst=False).dt.strftime(
        "%Y%m%d").astype(np.int64)  # fmt: skip
    for c in ("k", "close", "n", "value"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["value"] *= scale
    return df


def day_sums(df: pd.DataFrame) -> tuple[float, float]:
    """(lottery-call premium turnover, all stock-option premium turnover) for one day's normalised file."""
    fut = df[(df["inst"] == "fut") & (df["close"] > 0)].sort_values("exp")
    under = fut.groupby("sym")["close"].first()
    o = df[(df["inst"] == "opt") & (df["n"] > 0) & (df["close"] > 0) & df["typ"].isin(["CE", "PE"])]
    o = o[o["sym"].isin(under.index)]
    if o.empty:
        return 0.0, 0.0
    u = o["sym"].map(under).to_numpy(dtype=float)
    k, c = o["k"].to_numpy(dtype=float), o["close"].to_numpy(dtype=float)
    prem = o["value"].to_numpy(dtype=float) * c / (k + c)
    hot = (o["typ"].to_numpy() == "CE") & (k > OTM * u) & (c < CHEAP * u)
    return float(prem[hot].sum()), float(prem.sum())


def read_day(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        raw = pd.read_csv(io.BytesIO(z.read(name)), dtype=str, index_col=False)
    return normalise(raw)


def _one(d: int) -> tuple[int, tuple[float, float] | None]:
    path = file_for(d)
    return d, None if path is None else day_sums(read_day(path))


def daily_sums(days: list[int]) -> dict[int, tuple[float, float]]:
    """yyyymmdd -> (lottery premium, all premium); cached, days without a file left out."""
    have: dict[int, tuple[float, float] | None] = {}
    if CACHE273.exists():
        have = pickle.loads(CACHE273.read_bytes())  # noqa: S301 - written here
    todo = [d for d in days if d not in have]
    if todo:
        with Pool(4) as pool:
            for d, v in pool.imap_unordered(_one, todo, chunksize=8):
                have[d] = v
        CACHE273.write_bytes(pickle.dumps(have))
    return {d: v for d, v in have.items() if v is not None and v[1] > 0}


def weekly_shares(dates: np.ndarray, sums: dict[int, tuple[float, float]]) -> tuple[np.ndarray, np.ndarray]:
    """(index of each week's last trading day, the week's lottery share or NaN when not computable)."""
    ends = week_ends(dates)
    share = np.full(len(ends), np.nan)
    start = 0
    for j, e in enumerate(ends):
        days = [int(x) for x in dates[start : e + 1]]
        got = [sums[d] for d in days if d in sums]
        if len(got) >= min(MIN_DAYS, len(days)):
            share[j] = sum(a for a, _ in got) / sum(b for _, b in got)
        start = e + 1
    return ends, share


def zscores(share: np.ndarray) -> np.ndarray:
    """Each week's share against the computable shares of the previous 52 weeks (at least 26 of them)."""
    z = np.full(len(share), np.nan)
    for j in range(len(share)):
        past = share[max(0, j - LOOKBACK) : j]
        past = past[np.isfinite(past)]
        if math.isfinite(share[j]) and len(past) >= MIN_HISTORY:
            sd = float(np.std(past, ddof=1))
            if sd > 0:
                z[j] = (share[j] - float(past.mean())) / sd
    return z


def signals(z: np.ndarray, direction: str) -> np.ndarray:
    """+1 long, -1 short, 0 flat; NaN z is flat."""
    s = np.where(z > Z_EDGE, -1.0, np.where(z < -Z_EDGE, 1.0, 0.0))
    return s if direction == "contrarian" else -s


def positions(n: int, ends: np.ndarray, z: np.ndarray, sig: np.ndarray) -> np.ndarray:
    """w[t], held from close t-1 to close t. A reading at close i is traded at close i+1, so held from day i+2 to the
    day after the next reading; NaN before the first week with a reading."""
    w = np.full(n, np.nan)
    first = np.flatnonzero(np.isfinite(z))
    if not len(first):
        return w
    for j in range(int(first[0]), len(ends)):
        i = int(ends[j])
        end = int(ends[j + 1]) + 2 if j + 1 < len(ends) else n
        w[i + 2 : min(end, n)] = sig[j]
    return w


def daily(m: Mkt, w: np.ndarray, scale: float) -> np.ndarray:
    """Round 5's Nifty futures book with a round trip at each monthly expiry carried through in a position."""
    m.cost_scale = scale
    net = close_to_close(m, w)
    m.cost_scale = 1.0
    buy, sell = side_costs("nifty", scale)
    a = np.nan_to_num(w)
    carried = np.minimum(np.abs(a), np.abs(np.r_[a[1:], 0.0]))
    roll = np.zeros(len(net))
    roll[m.expiry] = carried[m.expiry] * (buy + sell)
    out: np.ndarray = net - roll
    return out


def series(m: Mkt, w: np.ndarray, scale: float, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    return monthly(m.dates, daily(m, w, scale), lo, hi)


# ------------------------------------------------------------------ stages


def prepare() -> tuple[Mkt, np.ndarray, np.ndarray, np.ndarray]:
    m = build("nifty")
    days = [int(d) for d in m.dates if FIRST273 <= d <= TEST273[1]]
    ends, share = weekly_shares(m.dates, daily_sums(days))
    share[m.dates[ends] < FIRST273] = np.nan
    return m, ends, share, zscores(share)


def in_window(m: Mkt, ends: np.ndarray, lo: int, hi: int) -> np.ndarray:
    d = m.dates[ends]
    out: np.ndarray = (d >= lo) & (d <= hi)
    return out


def row(m: Mkt, w: np.ndarray, scale: float, lo: int, hi: int) -> dict[str, Any]:
    ms, x = series(m, w, scale, lo, hi)
    _, mk = monthly(m.dates, np.where(np.isfinite(daily(m, w, scale)), market(m), np.nan), lo, hi)
    _, beta = excess_over_market(ms, x, mk)
    return {**summarise(ms, x), "beta": beta, "monthly": [[int(a), float(b)] for a, b in zip(ms, x, strict=True)]}


def main(stage: str) -> None:
    OUT273.mkdir(parents=True, exist_ok=True)
    m, ends, share, z = prepare()
    fitw = in_window(m, ends, *FIT273)
    if stage == "check":
        zf = z[fitw]
        res = {"fit_weeks": int(fitw.sum()), "share_computable": float(np.isfinite(share[fitw]).mean()),
               "weeks_with_z": int(np.isfinite(zf).sum()), "first_z_week": int(m.dates[ends][np.isfinite(z)][0]),
               "z_above_1": float(np.mean(zf > Z_EDGE)), "z_below_minus_1": float(np.mean(zf < -Z_EDGE)),
               "median_share_fit": float(np.nanmedian(share[fitw])),
               "median_share_test": float(np.nanmedian(share[in_window(m, ends, *TEST273)])),
               "test_weeks_computable": float(np.isfinite(share[in_window(m, ends, *TEST273)]).mean())}  # fmt: skip
        res["passes"] = bool(res["share_computable"] >= MIN_SHARE_WEEKS)
        save(OUT273 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    if not json.loads((OUT273 / "data_check.json").read_text())["passes"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for direction in GRID273:
            w = positions(len(m.dates), ends, z, signals(z, direction))
            r = row(m, w, scale, *FIT273)
            r = {"direction": direction, **r, "qualifies": qualifies(r)}
            rows.append(r)
            print(stage, direction, round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), r["qualifies"])  # fmt: skip
        if stage == "gross":
            save(OUT273 / "gross.json", [{k: v for k, v in r.items() if k != "monthly"} for r in rows])
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT273 / "fit.json", {"grid": rows})
        save(OUT273 / "frozen.json", {"direction": None if best is None else best["direction"]})
        print("frozen", None if best is None else best["direction"])
        return
    frozen = json.loads((OUT273 / "frozen.json").read_text())["direction"]
    if frozen is None:
        print("nothing frozen, no test")
        return
    sig = signals(z, frozen)
    w = positions(len(m.dates), ends, z, sig)
    ms, x = series(m, w, 1.0, *TEST273)
    _, x15 = series(m, w, 1.5, *TEST273)
    out = {**judge(ms, x, x15, BAR273), "direction": frozen,
           "monthly": [[int(a), float(b)] for a, b in zip(ms, x, strict=True)]}  # fmt: skip
    keep = ("ann_return", "t_nw", "p_one_sided", "years_up", "years", "beta")
    out["costs_x2"] = {k: v for k, v in row(m, w, 2.0, *TEST273).items() if k in keep}
    out["before_costs"] = {k: v for k, v in row(m, w, 0.0, *TEST273).items() if k in keep}
    out["half_2021_2023"] = {k: v for k, v in row(m, w, 1.0, 20210101, 20231231).items() if k in keep}
    out["half_2024_on"] = {k: v for k, v in row(m, w, 1.0, 20240101, TEST273[1]).items() if k in keep}
    out["long_side"] = {k: v for k, v in row(m, np.where(w > 0, w, np.where(np.isnan(w), w, 0.0)), 1.0,
                                             *TEST273).items() if k in keep}  # fmt: skip
    out["short_side"] = {k: v for k, v in row(m, np.where(w < 0, w, np.where(np.isnan(w), w, 0.0)), 1.0,
                                              *TEST273).items() if k in keep}  # fmt: skip
    out["beta"] = row(m, w, 1.0, *TEST273)["beta"]
    save(OUT273 / "test_lottery.json", out)
    print("test", frozen, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"],
          out["p_bootstrap"], out["passes"])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
