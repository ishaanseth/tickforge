"""Round 250: liquid shares held only during the session, picked by a model trained on earlier years
(docs/round250_plan.md), idea 340.

Each day the 200 most traded EQ shares are ranked by a ridge + LightGBM model of the next session's return (open to
close), retrained each January on earlier years only; the top N are bought and the bottom N sold at the next open and
both closed at that day's close.

Usage: python r250.py table | check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import Any

import numpy as np
import ohlc250
import pandas as pd
import r8
from pit import judge
from r3common import ROOT, save, summarise

OUT250 = ROOT / "results" / "round250"
TABLE250 = ROOT / "data" / "india" / "table250.npz"
N_TESTS250 = 340  # 339 tests to round 249, 1 idea here
ALPHA250 = 0.05 / N_TESTS250
FIT250 = (201101, 202012)
TEST250 = (202101, 202611)
START250 = 20081001
UNIVERSE = 200
GRID = (10, 20, 40)
MAX_LOG_MOVE = 0.4
TARGET_CLIP = 0.2

FEATURES = (
    "sr1", "sr5", "sr21", "sr63", "on1", "on5", "on21", "on63", "dr1", "dr5", "dr21", "mom",
    "vol21", "max21", "rng1", "rng21", "clv1", "clv5", "vshock", "tshock", "size", "amihud", "lnc", "hi252",
)  # fmt: skip


# ------------------------------------------------------------------ costs (the plan)

EXCH, SEBI, STAMP, BROKER, GST, STT, SLIP = 0.0000297, 0.000001, 0.00003, 0.0001, 0.18, 0.00025, 0.0002


def side_costs(scale: float = 1.0) -> tuple[float, float]:
    """(buy, sell) cost per rupee traded for an intraday equity trade, times scale."""
    fees = EXCH + SEBI + BROKER
    buy = fees + STAMP + GST * fees + SLIP
    sell = fees + STT + GST * fees + SLIP
    return buy * scale, sell * scale


def round_trip(scale: float = 1.0) -> float:
    b, s = side_costs(scale)
    return b + s


# ------------------------------------------------------------------ panel to a long table


def adjusted_prev(z: dict[str, np.ndarray]) -> np.ndarray:
    """NSE's previous close divided by each split or bonus ratio on its ex-date (round 8's Yahoo events)."""
    prev = z["prev"].astype(np.float64)
    close = z["close"].astype(np.float64)
    panel = np.load(r8.DATA8 / "panel.npz", allow_pickle=True)
    sym_col = {s: j for j, s in enumerate(z["symbols"])}
    col = {}
    for isin, sym in zip(panel["isin"], panel["symbol"], strict=True):
        j = sym_col.get(str(sym))
        if j is not None:
            col[str(isin)] = j
    r8.apply_splits(z["dates"], close, prev, col, r8.read_splits())
    return prev


def rank_cs(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Cross-sectional rank of each row over the masked cells, scaled to -0.5..0.5; missing -> 0."""
    out = np.zeros_like(x, dtype=np.float32)
    for t in range(x.shape[0]):
        m = mask[t] & np.isfinite(x[t])
        k = int(m.sum())
        if k < 2:
            continue
        r = pd.Series(x[t, m]).rank(method="average").to_numpy()
        out[t, m] = (r - 1.0) / (k - 1.0) - 0.5
    return out


def universe(close: np.ndarray, value: np.ndarray, size: int = UNIVERSE) -> tuple[np.ndarray, np.ndarray]:
    """(mask of day t's universe, 60-day median rupees traded)."""
    c = pd.DataFrame(close)
    cnt = c.notna().rolling(60, min_periods=1).sum().to_numpy()
    med = pd.DataFrame(value).rolling(60, min_periods=55).median().to_numpy()
    ok = (cnt >= 55) & (close >= 20.0) & np.isfinite(med)
    score = np.where(ok, med, -np.inf)
    mask = np.zeros_like(ok)
    for t in range(len(close)):
        n = int(ok[t].sum())
        if n == 0:
            continue
        top = np.argpartition(-score[t], min(size, n) - 1)[: min(size, n)]
        mask[t, top] = True
    return mask, med


def build_table() -> None:
    z = ohlc250.load()
    dates = z["dates"]
    o, h, low, c = (z[k].astype(np.float64) for k in ("open", "high", "low", "close"))
    v, n = z["value"].astype(np.float64), z["trades"].astype(np.float64)
    p = adjusted_prev(z)
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = c / o - 1.0
        on = np.log(o / p)
        dr = np.log(c / p)
        bad = (np.abs(on) > MAX_LOG_MOVE) | (np.abs(dr) > MAX_LOG_MOVE) | ~(o > 0) | ~(c > 0)
        on = np.where(bad, np.nan, np.expm1(on))
        dr = np.where(bad, np.nan, dr)
        sr = np.where(~(o > 0) | ~(c > 0) | (np.abs(np.log(c / o)) > MAX_LOG_MOVE), np.nan, sr)
        rng = np.where((h > 0) & (low > 0), np.log(h / low), np.nan)
        clv = np.where(h > low, (c - low) / (h - low), 0.5)
        clv = np.where(np.isfinite(c), clv, np.nan)
    mask, med = universe(c, v)

    def roll(x: np.ndarray, w: int, how: str = "mean", minp: float = 0.8) -> np.ndarray:
        r = pd.DataFrame(x).rolling(w, min_periods=max(1, int(w * minp)))
        return np.asarray(getattr(r, how)().to_numpy(), dtype=np.float64)

    with np.errstate(divide="ignore", invalid="ignore"):
        medn = pd.DataFrame(n).rolling(60, min_periods=30).median().to_numpy()
        raw: dict[str, Callable[[], Any]] = {
            "sr1": lambda: sr, "sr5": lambda: roll(sr, 5), "sr21": lambda: roll(sr, 21), "sr63": lambda: roll(sr, 63),
            "on1": lambda: on, "on5": lambda: roll(on, 5), "on21": lambda: roll(on, 21), "on63": lambda: roll(on, 63),
            "dr1": lambda: dr, "dr5": lambda: roll(dr, 5, "sum"), "dr21": lambda: roll(dr, 21, "sum"),
            "mom": lambda: pd.DataFrame(roll(dr, 231, "sum")).shift(21).to_numpy(),
            "vol21": lambda: roll(dr, 21, "std"), "max21": lambda: roll(dr, 21, "max"),
            "rng1": lambda: rng, "rng21": lambda: roll(rng, 21), "clv1": lambda: clv, "clv5": lambda: roll(clv, 5),
            "vshock": lambda: np.log(v / med), "tshock": lambda: np.log(n / medn), "size": lambda: np.log(med),
            "amihud": lambda: roll(np.abs(dr) / (v / 1e7), 21), "lnc": lambda: np.log(c),
            "hi252": lambda: np.log(c / pd.DataFrame(c).rolling(252, min_periods=200).max().to_numpy()),
        }  # fmt: skip
    # next session's return, known only after day t + 1's close
    nxt = np.vstack([sr[1:], np.full((1, sr.shape[1]), np.nan)])
    keep = mask & (dates[:, None] >= START250)
    rows_t, rows_j = np.nonzero(keep)
    feats = np.zeros((len(rows_t), len(FEATURES)), dtype=np.float32)
    for k, f in enumerate(FEATURES):
        with np.errstate(divide="ignore", invalid="ignore"):
            x = np.asarray(raw[f](), dtype=np.float64)
        feats[:, k] = rank_cs(x, keep)[rows_t, rows_j]
        print("measure", f, flush=True)
    target_day = np.r_[dates[1:], 0][rows_t]
    np.savez_compressed(TABLE250, day=dates[rows_t], target_day=target_day, sym=rows_j.astype(np.int32),
                        X=feats, y=nxt[rows_t, rows_j].astype(np.float64))  # fmt: skip
    print("rows", len(rows_t), "days", len(np.unique(rows_t)))


def load_table(path: Any = TABLE250) -> dict[str, np.ndarray]:
    z = np.load(path)
    return {k: z[k] for k in z.files}


# ------------------------------------------------------------------ model


def demeaned_target(day: np.ndarray, y: np.ndarray) -> np.ndarray:
    yc = np.clip(y, -TARGET_CLIP, TARGET_CLIP)
    s = pd.Series(yc)
    return np.asarray(yc - s.groupby(day).transform("mean").to_numpy(), dtype=np.float64)


def standardise_by_day(day: np.ndarray, x: np.ndarray) -> np.ndarray:
    s = pd.Series(x)
    g = s.groupby(day)
    sd = g.transform("std").to_numpy()
    return np.where(sd > 0, (x - g.transform("mean").to_numpy()) / np.where(sd > 0, sd, 1.0), 0.0)


def fit_predict(xtr: np.ndarray, ytr: np.ndarray, xte: np.ndarray, day_te: np.ndarray, seed: int = 250) -> np.ndarray:
    import lightgbm as lgb

    a = np.c_[np.ones(len(xtr)), xtr]
    reg = np.eye(a.shape[1])
    reg[0, 0] = 0.0
    beta = np.linalg.solve(a.T @ a + 1.0 * reg, a.T @ ytr)
    p1 = np.c_[np.ones(len(xte)), xte] @ beta
    m = lgb.LGBMRegressor(n_estimators=300, num_leaves=31, learning_rate=0.05, min_child_samples=500,
                          subsample=0.5, subsample_freq=1, colsample_bytree=0.8, random_state=seed,
                          n_jobs=4, verbose=-1)  # fmt: skip
    m.fit(xtr, ytr)
    p2 = np.asarray(m.predict(xte), dtype=np.float64)
    both = np.add(0.5 * standardise_by_day(day_te, np.asarray(p1)), 0.5 * standardise_by_day(day_te, p2))
    return np.asarray(both, dtype=np.float64)


def walk_forward(tab: dict[str, np.ndarray], years: list[int]) -> np.ndarray:
    """Prediction for every row whose target day is in one of `years`, each year from a model trained only on rows
    whose target day came before it. NaN elsewhere."""
    pred = np.full(len(tab["y"]), np.nan)
    ok_y = np.isfinite(tab["y"])
    # demean only over rows that have a target
    s = pd.Series(np.where(ok_y, np.clip(tab["y"], -TARGET_CLIP, TARGET_CLIP), np.nan))
    ydm = (s - s.groupby(tab["day"]).transform("mean")).to_numpy()
    for y in years:
        tr = (tab["target_day"] < y * 10000) & np.isfinite(ydm) & (tab["target_day"] > 0)
        te = tab["target_day"] // 10000 == y
        if not te.any():
            continue
        pred[te] = fit_predict(tab["X"][tr], ydm[tr], tab["X"][te], tab["day"][te])
        print("year", y, "train", int(tr.sum()), "predict", int(te.sum()), flush=True)
    return pred


# ------------------------------------------------------------------ the book


def daily_book(tab: dict[str, np.ndarray], pred: np.ndarray, n: int, scale: float = 1.0,
               gross: bool = False) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """(target days, return per rupee of the long side) of the long-short session book."""
    rt = 0.0 if gross else round_trip(scale)
    ok = np.isfinite(pred)
    df = pd.DataFrame({"td": tab["target_day"][ok], "p": pred[ok], "y": tab["y"][ok]})
    out_d, out_r = [], []
    for td, g in df.groupby("td", sort=True):
        if len(g) < 2 * n:
            continue
        order = np.argsort(-g["p"].to_numpy(), kind="stable")
        y = g["y"].to_numpy()
        lo, sh = y[order[:n]], y[order[-n:]]
        pl = np.where(np.isfinite(lo), lo - rt, 0.0).sum()
        ps = np.where(np.isfinite(sh), -sh - rt, 0.0).sum()
        out_d.append(int(td))
        out_r.append((pl + ps) / n)
    return np.array(out_d), np.array(out_r)


def monthly(days: np.ndarray, r: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    ym = days // 100
    sel = (ym >= lo) & (ym <= hi)
    s = pd.Series(r[sel]).groupby(ym[sel]).sum()
    return s.index.to_numpy(), s.to_numpy()


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def predictions(years: list[int], name: str) -> np.ndarray:
    cache = ROOT / "data" / "india" / f"pred250_{name}.npy"
    if cache.exists():
        loaded: np.ndarray = np.load(cache)
        return loaded
    p = walk_forward(load_table(), years)
    np.save(cache, p)
    return p


def main(stage: str) -> None:
    OUT250.mkdir(parents=True, exist_ok=True)
    if stage == "table":
        build_table()
        return
    tab = load_table()
    if stage == "check":
        fit = (tab["target_day"] // 100 >= FIT250[0]) & (tab["target_day"] // 100 <= FIT250[1])
        df = pd.DataFrame({"td": tab["target_day"][fit], "ok": np.isfinite(tab["y"][fit])})
        per = df.groupby("td")["ok"].sum()
        share = float((per >= 150).mean())
        res = {"fit_days": len(per), "share_days_150": share, "median_names": float(per.median()), "ok": share >= 0.9}
        save(OUT250 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    if not json.loads((OUT250 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        pred = predictions(list(range(FIT250[0] // 100, FIT250[1] // 100 + 1)), "fit")
        rows = []
        for n in GRID:
            d, r = daily_book(tab, pred, n, gross=stage == "gross")
            s = summarise(*monthly(d, r, *FIT250))
            rows.append({"n": n, **s, "qualifies": qualifies(s)})
            print(stage, n, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], flush=True)
        if stage == "gross":
            save(OUT250 / "gross.json", [{"n": r["n"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"],
                                          "sharpe": r["sharpe"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT250 / "fit.json", {"grid": rows})
        save(OUT250 / "frozen.json", {"n": None if best is None else best["n"]})
        print("frozen", None if best is None else best["n"])
    elif stage == "test":
        n = json.loads((OUT250 / "frozen.json").read_text())["n"]
        if n is None:
            raise SystemExit("nothing frozen")
        pred = predictions(list(range(TEST250[0] // 100, TEST250[1] // 100 + 1)), "test")
        m, x = monthly(*daily_book(tab, pred, n), *TEST250)
        _, x15 = monthly(*daily_book(tab, pred, n, 1.5), *TEST250)
        v = judge(m, x, x15, ALPHA250)
        save(OUT250 / "test.json", {"n": n, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
