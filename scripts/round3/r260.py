"""Round 260: Donchian breakouts and Bollinger Band reversals on every stock future (docs/round260_plan.md),
ideas 357 and 358.

Usage: python r260.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
import r250
import r251
import r252
import r257
from pit import judge
from r3common import ROOT, save, summarise

OUT260 = ROOT / "results" / "round260"
N_TESTS260 = 358  # 356 tests to round 259, 2 ideas here
ALPHA260 = 0.05 / N_TESTS260
FIT260 = (201607, 202012)
TEST260 = (202101, 202611)
IDEAS = ("donchian", "bollinger")


def stateful(enter_long: np.ndarray, enter_short: np.ndarray, exit_long: np.ndarray, exit_short: np.ndarray,
             ok: np.ndarray) -> np.ndarray:  # fmt: skip
    pos = np.zeros(enter_long.shape)
    cur = np.zeros(enter_long.shape[1])
    for t in range(len(pos)):
        cur[~ok[t]] = 0.0
        cur[(cur > 0) & exit_long[t]] = 0.0
        cur[(cur < 0) & exit_short[t]] = 0.0
        flat = ok[t] & (cur == 0)
        cur[flat & enter_long[t]] = 1.0
        cur[flat & enter_short[t] & ~enter_long[t]] = -1.0
        pos[t] = cur
    return pos


def donchian(h: np.ndarray, low: np.ndarray, c: np.ndarray) -> np.ndarray:
    def hh(n: int) -> np.ndarray:
        return np.asarray(pd.DataFrame(h).rolling(n, min_periods=n).max().shift(1).to_numpy(), dtype=np.float64)

    def ll(n: int) -> np.ndarray:
        return np.asarray(pd.DataFrame(low).rolling(n, min_periods=n).min().shift(1).to_numpy(), dtype=np.float64)

    h20, l20, h10, l10 = hh(20), ll(20), hh(10), ll(10)
    with np.errstate(invalid="ignore"):
        return stateful(c > h20, c < l20, c < l10, c > h10, np.isfinite(c) & np.isfinite(h20) & np.isfinite(l20))


def bollinger(c: np.ndarray) -> np.ndarray:
    r = pd.DataFrame(c).rolling(20, min_periods=20)
    mid, sd = r.mean().to_numpy(), r.std().to_numpy()
    with np.errstate(invalid="ignore"):
        return stateful(c < mid - 2 * sd, c > mid + 2 * sd, c > mid, c < mid, np.isfinite(c) & np.isfinite(sd))


def main(stage: str) -> None:
    OUT260.mkdir(parents=True, exist_ok=True)
    px = r257.prices()
    dates = px["dates"]
    fret, traded = r251.futures_returns(dates, px["syms"], px["sret"])
    fu = r251.futures()
    have = np.array([int(d) in fu for d in dates])
    fret, traded, _ = r252.fill(dates, fret, traded, px["sret"], have)
    fit = (dates // 100 >= FIT260[0]) & (dates // 100 <= FIT260[1])
    if stage == "check":
        h20 = pd.DataFrame(px["h"]).rolling(20, min_periods=20).max().to_numpy()
        per = (traded & np.isfinite(h20)).sum(axis=1)
        share = float((per[fit] >= 80).mean())
        res = {"fit_days": int(fit.sum()), "share_days_80": share, "ok": share >= 0.9}
        save(OUT260 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT260 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    pos = {"donchian": donchian(px["h"], px["l"], px["c"]), "bollinger": bollinger(px["c"])}
    if stage in ("fit", "gross"):
        mk = r257.market_monthly(dates, *FIT260)
        rows = []
        for k in IDEAS:
            m, x = r250.monthly(dates, r257.book(pos[k], traded, fret, gross=stage == "gross"), *FIT260)
            nm = np.array([mk[int(v)] for v in m])
            beta = float(np.cov(x, nm)[0, 1] / np.var(nm, ddof=1))
            s = summarise(m, x - beta * nm)
            rows.append({"idea": k, **s, "beta": beta, "qualifies": r257.qualifies(s)})
            print(stage, k, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "beta", round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT260 / "gross.json", [{"idea": q["idea"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in rows])  # fmt: skip
            return
        save(OUT260 / "fit.json", {"grid": rows})
        save(OUT260 / "frozen.json", {q["idea"]: (q["beta"] if q["qualifies"] else None) for q in rows})
    elif stage == "test":
        frozen = json.loads((OUT260 / "frozen.json").read_text())
        mk = r257.market_monthly(dates, *TEST260)
        out = {}
        for k, beta in frozen.items():
            if beta is None:
                continue
            m, x = r250.monthly(dates, r257.book(pos[k], traded, fret), *TEST260)
            _, x15 = r250.monthly(dates, r257.book(pos[k], traded, fret, 1.5), *TEST260)
            nm = np.array([mk[int(v)] for v in m])
            v = judge(m, x - beta * nm, x15 - beta * nm, ALPHA260)
            out[k] = {"beta": beta, **v}
            print(k, {z: v[z] for z in ("ann_return", "sharpe", "p_one_sided", "passes")})
        if not out:
            raise SystemExit("nothing frozen")
        save(OUT260 / "test.json", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
