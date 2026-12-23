"""Round 253: a monthly book of stock futures picked by a model trained on twelve years of shares
(docs/round253_plan.md), idea 343.

Usage: python r253.py check | fit | gross | test
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import r250
import r251
import r252
from pit import judge
from r3common import ROOT, save, summarise

OUT253 = ROOT / "results" / "round253"
N_TESTS253 = 343  # 342 tests to round 252, 1 idea here
ALPHA253 = 0.05 / N_TESTS253
FIT253 = (201607, 202012)
TEST253 = (202101, 202611)
GRID = (10, 20)
TARGET_CLIP = 0.5
HEDGE_RT = 0.00051


def signal_index(dates: np.ndarray) -> np.ndarray:
    """Indices of the last file day of each calendar month (the final month only if a later day exists)."""
    ym = dates // 100
    last = np.r_[ym[1:] != ym[:-1], False]
    return np.nonzero(last)[0]


def build() -> dict[str, Any]:
    dates, syms, sret = r251.share_returns()
    fret, traded = r251.futures_returns(dates, syms, sret)
    fu = r251.futures()
    have = np.array([int(d) in fu for d in dates])
    fret, traded, _ = r252.fill(dates, fret, traded, sret, have)
    sig = signal_index(dates)
    nxt = {int(a): int(b) for a, b in itertools.pairwise(sig)}
    tab = r250.load_table()
    di = {int(d): i for i, d in enumerate(dates)}
    idx = np.array([di[int(d)] for d in tab["day"]])
    keep = np.isin(idx, sig[:-1])
    rows = {k: v[keep] for k, v in tab.items()}
    rows["idx"] = idx[keep]
    lr = np.log1p(np.nan_to_num(sret))
    cum = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(lr, axis=0)])
    i, j = rows["idx"], rows["sym"]
    exit_ = np.array([nxt[int(a)] + 1 for a in i])
    ok = exit_ < len(dates)
    y = np.full(len(i), np.nan)
    y[ok] = cum[exit_[ok] + 1, j[ok]] - cum[i[ok] + 2, j[ok]]  # days t+2 .. next signal + 1
    rows["y"], rows["exit"] = y, exit_
    rows["end_day"] = np.where(ok, dates[np.minimum(exit_, len(dates) - 1)], 0)
    rows["has_fut"] = traded[i, j]  # round 252's universe on the signal day
    return {"dates": dates, "fret": fret, "rows": rows}


def walk_forward(rows: dict[str, np.ndarray], years: list[int]) -> np.ndarray:
    pred = np.full(len(rows["y"]), np.nan)
    s = pd.Series(np.clip(rows["y"], -TARGET_CLIP, TARGET_CLIP))
    ydm = (s - s.groupby(rows["day"]).transform("mean")).to_numpy()
    for yr in years:
        tr = (rows["end_day"] > 0) & (rows["end_day"] < yr * 10000) & np.isfinite(ydm)
        te = rows["day"] // 10000 == yr
        if te.any():
            pred[te] = r250.fit_predict(rows["X"][tr], ydm[tr], rows["X"][te], rows["day"][te])
            print("year", yr, "train", int(tr.sum()), "predict", int(te.sum()), flush=True)
    return pred


def book(data: dict[str, Any], pred: np.ndarray, n: int, scale: float = 1.0,
         gross: bool = False) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """(days, daily return per rupee of the long side, after futures costs) of the monthly book."""
    rows, fret, dates = data["rows"], data["fret"], data["dates"]
    cost = 0.0 if gross else r251.round_trip(scale) / 2.0
    ok = np.isfinite(pred) & rows["has_fut"]
    df = pd.DataFrame({"i": rows["idx"][ok], "j": rows["sym"][ok], "p": pred[ok], "x": rows["exit"][ok]})
    held_l: set[int] = set()
    held_s: set[int] = set()
    out: dict[int, float] = {}
    for i, g in df.groupby("i", sort=True):
        ex = int(g["x"].iloc[0])
        if len(g) < 2 * n or ex >= len(dates):
            continue
        g = g.sort_values("p", ascending=False, kind="stable")
        new_l, new_s = set(g["j"].iloc[:n].tolist()), set(g["j"].iloc[-n:].tolist())
        changes = len(new_l ^ held_l) + len(new_s ^ held_s)
        held_l, held_s = new_l, new_s
        first = int(i) + 2
        out[int(dates[first])] = out.get(int(dates[first]), 0.0) - changes * cost / n
        for k in range(first, ex + 1):
            rl, rs = fret[k, list(held_l)], fret[k, list(held_s)]
            out[int(dates[k])] = out.get(int(dates[k]), 0.0) + (np.nansum(rl) - np.nansum(rs)) / n
    d = np.array(sorted(out))
    return d, np.array([out[x] for x in d])


def nifty_monthly(dates: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    nd = r251.nifty_daily(dates)
    return r250.monthly(dates, np.nan_to_num(nd), lo, hi)


def beyond(m: np.ndarray, x: np.ndarray, nm: np.ndarray, nx: np.ndarray, beta: float,
           scale: float = 1.0) -> np.ndarray:  # fmt: skip
    mk = dict(zip(nm.tolist(), nx.tolist(), strict=True))
    out: np.ndarray = x - beta * np.array([mk[int(v)] for v in m]) - abs(beta) * HEDGE_RT * scale
    return out


def main(stage: str) -> None:
    OUT253.mkdir(parents=True, exist_ok=True)
    data = build()
    rows = data["rows"]
    fit_sig = (rows["day"] // 100 >= FIT253[0]) & (rows["day"] // 100 <= FIT253[1])
    if stage == "check":
        per = pd.Series(rows["has_fut"][fit_sig]).groupby(rows["day"][fit_sig]).sum()
        res: dict[str, Any] = {str(n): float((per >= 4 * n).mean()) for n in GRID}
        res.update({"signal_days": len(per), "median_with_future": float(per.median()),
                    "ok": {str(n): float((per >= 4 * n).mean()) >= 0.9 for n in GRID}})  # fmt: skip
        save(OUT253 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT253 / "data_check.json").read_text())["ok"]
    grid = [n for n in GRID if chk[str(n)]]
    cache = ROOT / "data" / "india" / "pred253_{}.npy"
    if stage in ("fit", "gross"):
        path = Path(str(cache).format("fit"))
        pred = np.load(path) if path.exists() else walk_forward(rows, list(range(2016, 2021)))
        np.save(path, pred)
        nm, nx = nifty_monthly(data["dates"], *FIT253)
        grid_res: list[dict[str, Any]] = []
        for n in grid:
            d, r = book(data, pred, n, gross=stage == "gross")
            m, x = r250.monthly(d, r, *FIT253)
            mk = dict(zip(nm.tolist(), nx.tolist(), strict=True))
            nmx = np.array([mk[int(v)] for v in m])
            beta = float(np.cov(x, nmx)[0, 1] / np.var(nmx, ddof=1))
            s = summarise(m, beyond(m, x, nm, nx, beta))
            grid_res.append({"n": n, **s, "beta": beta, "raw_ann_return": float(x.mean() * 12),
                        "qualifies": r251.qualifies(s)})  # fmt: skip
            print(stage, n, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "beta", round(beta, 2), "raw", round(float(x.mean() * 12), 4), flush=True)  # fmt: skip
        if stage == "gross":
            save(OUT253 / "gross.json", [{"n": q["n"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in grid_res])  # fmt: skip
            return
        best = max((q for q in grid_res if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        save(OUT253 / "fit.json", {"grid": grid_res})
        save(OUT253 / "frozen.json", {"n": None if best is None else best["n"],
                                      "beta": None if best is None else best["beta"]})  # fmt: skip
        print("frozen", None if best is None else best["n"])
    elif stage == "test":
        fz = json.loads((OUT253 / "frozen.json").read_text())
        if fz["n"] is None:
            raise SystemExit("nothing frozen")
        path = Path(str(cache).format("test"))
        pred = np.load(path) if path.exists() else walk_forward(rows, list(range(2021, 2027)))
        np.save(path, pred)
        nm, nx = nifty_monthly(data["dates"], *TEST253)
        m, x = r250.monthly(*book(data, pred, fz["n"]), *TEST253)
        _, x15 = r250.monthly(*book(data, pred, fz["n"], 1.5), *TEST253)
        v = judge(m, beyond(m, x, nm, nx, fz["beta"]), beyond(m, x15, nm, nx, fz["beta"], 1.5), ALPHA253)
        save(OUT253 / "test.json", {"n": fz["n"], "beta": fz["beta"], **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
