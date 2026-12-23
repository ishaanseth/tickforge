"""Round 252: round 251's weekly futures book, with days that have no F&O file filled from the shares
(docs/round252_plan.md), idea 342.

Usage: python r252.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import r250
import r251
from pit import judge
from r3common import ROOT, save, summarise

OUT252 = ROOT / "results" / "round252"
N_TESTS252 = 342  # 341 tests to round 251, 1 idea here
ALPHA252 = 0.05 / N_TESTS252
CARRY = 5  # trading days a missing F&O file's universe may come from


def fill(dates: np.ndarray, fret: np.ndarray, traded: np.ndarray, sret: np.ndarray,
         have: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:  # fmt: skip
    """(returns with no-file days taken from the shares, universe carried over no-file days, filled-day mask)."""
    fret, traded = fret.copy(), traded.copy()
    filled = np.zeros(len(dates), dtype=bool)
    last = -(10**9)
    for k in range(len(dates)):
        if have[k]:
            last = k
        elif k - last <= CARRY:
            traded[k] = traded[last]
        if not have[k] or (k > 0 and not have[k - 1]):
            fret[k] = sret[k]
            filled[k] = True
    return fret, traded, filled


def build() -> dict[str, Any]:
    dates, syms, sret = r251.share_returns()
    fret, traded = r251.futures_returns(dates, syms, sret)
    fu = r251.futures()
    have = np.array([int(d) in fu for d in dates])
    fret, traded, filled = fill(dates, fret, traded, sret, have)
    tab = r250.load_table()
    di = {int(d): i for i, d in enumerate(dates)}
    idx = np.array([di[int(d)] for d in tab["day"]])
    sig = idx % r251.STEP == 0
    rows = {k: v[sig] for k, v in tab.items()}
    rows["idx"] = idx[sig]
    lr = np.log1p(np.nan_to_num(sret))
    cum = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(lr, axis=0)])
    i, j = rows["idx"], rows["sym"]
    ok = i + r251.STEP + 1 < len(dates)
    y = np.full(len(i), np.nan)
    y[ok] = cum[i[ok] + r251.STEP + 2, j[ok]] - cum[i[ok] + 2, j[ok]]
    rows["y"] = y
    rows["end_day"] = np.where(ok, dates[np.minimum(i + r251.STEP + 1, len(dates) - 1)], 0)
    rows["has_fut"] = traded[i, j]
    return {"dates": dates, "fret": fret, "rows": rows, "filled": filled}


def filled_share(data: dict[str, Any], d: np.ndarray, lo: int, hi: int) -> float:
    f = dict(zip(data["dates"].tolist(), data["filled"].tolist(), strict=True))
    sel = [int(x) for x in d if lo <= x // 100 <= hi]
    return float(np.mean([f[x] for x in sel])) if sel else float("nan")


def main(stage: str) -> None:
    OUT252.mkdir(parents=True, exist_ok=True)
    data = build()
    rows = data["rows"]
    fit_sig = (rows["day"] // 100 >= r251.FIT251[0]) & (rows["day"] // 100 <= r251.FIT251[1])
    if stage == "check":
        per = pd.Series(rows["has_fut"][fit_sig]).groupby(rows["day"][fit_sig]).sum()
        res: dict[str, Any] = {str(n): float((per >= 4 * n).mean()) for n in r251.GRID}
        res.update({"signal_days": len(per), "median_with_future": float(per.median()),
                    "ok": {str(n): float((per >= 4 * n).mean()) >= 0.9 for n in r251.GRID}})  # fmt: skip
        save(OUT252 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT252 / "data_check.json").read_text())["ok"]
    grid = [n for n in r251.GRID if chk[str(n)]]
    cache = ROOT / "data" / "india" / "pred252_{}.npy"
    if stage in ("fit", "gross"):
        path = Path(str(cache).format("fit"))
        pred = np.load(path) if path.exists() else r251.walk_forward(rows, list(range(2016, 2021)))
        np.save(path, pred)
        md = dict(zip(data["dates"].tolist(), r251.nifty_daily(data["dates"]).tolist(), strict=True))
        grid_res: list[dict[str, Any]] = []
        for n in grid:
            d, r, cnt = r251.book(data, pred, n, gross=stage == "gross")
            m, x = r250.monthly(d, r, *r251.FIT251)
            s = summarise(m, x)
            sel = (d // 100 >= r251.FIT251[0]) & (d // 100 <= r251.FIT251[1])
            mk = np.array([md.get(int(v), np.nan) for v in d[sel]])
            okm = np.isfinite(mk)
            beta = float(np.cov(r[sel][okm], mk[okm])[0, 1] / np.var(mk[okm], ddof=1))
            grid_res.append({"n": n, **s, "beta_daily": beta, **cnt, "qualifies": r251.qualifies(s),
                        "filled_day_share": filled_share(data, d, *r251.FIT251)})  # fmt: skip
            print(stage, n, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "beta", round(beta, 2), flush=True)  # fmt: skip
        if stage == "gross":
            save(OUT252 / "gross.json", [{"n": q["n"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in grid_res])  # fmt: skip
            return
        best = max((q for q in grid_res if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        save(OUT252 / "fit.json", {"grid": grid_res})
        save(OUT252 / "frozen.json", {"n": None if best is None else best["n"]})
        print("frozen", None if best is None else best["n"])
    elif stage == "test":
        n = json.loads((OUT252 / "frozen.json").read_text())["n"]
        if n is None:
            raise SystemExit("nothing frozen")
        path = Path(str(cache).format("test"))
        pred = np.load(path) if path.exists() else r251.walk_forward(rows, list(range(2021, 2027)))
        np.save(path, pred)
        d, r, _ = r251.book(data, pred, n)
        m, x = r250.monthly(d, r, *r251.TEST251)
        d15, r15, _ = r251.book(data, pred, n, 1.5)
        _, x15 = r250.monthly(d15, r15, *r251.TEST251)
        v = judge(m, x, x15, ALPHA252)
        save(OUT252 / "test.json", {"n": n, **v, "filled_day_share": filled_share(data, d, *r251.TEST251)})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
