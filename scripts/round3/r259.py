"""Round 259: "open equals high" and "open equals low" on stock futures (docs/round259_plan.md), idea 356.

Usage: python r259.py check | fit | gross | test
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
import r257
from pit import judge
from r3common import ROOT, save, summarise

OUT259 = ROOT / "results" / "round259"
N_TESTS259 = 356  # 355 tests to round 258, 1 idea here
ALPHA259 = 0.05 / N_TESTS259
FIT259 = (201607, 202012)
TEST259 = (202101, 202611)
GRID = (1, 5)
TOUCH, MOVE = 0.0005, 0.01


def signals(z: dict[str, np.ndarray]) -> np.ndarray:
    o, h, low, c = (z[k].astype(np.float64) for k in ("open", "high", "low", "close"))
    with np.errstate(invalid="ignore", divide="ignore"):
        oh = (o >= h * (1 - TOUCH)) & (c <= o * (1 - MOVE))
        ol = (o <= low * (1 + TOUCH)) & (c >= o * (1 + MOVE))
    return np.where(oh, -1.0, 0.0) + np.where(ol, 1.0, 0.0)


def positions(sig: np.ndarray, traded: np.ndarray, hold: int) -> np.ndarray:
    s = np.where(traded, sig, 0.0)
    acc = pd.DataFrame(s).rolling(hold, min_periods=1).sum().to_numpy()
    return np.asarray(np.sign(acc), dtype=np.float64)


def main(stage: str) -> None:
    OUT259.mkdir(parents=True, exist_ok=True)
    z = ohlc250.load()
    dates, syms, sret = r251.share_returns()
    fret, traded = r251.futures_returns(dates, syms, sret)
    fu = r251.futures()
    have = np.array([int(d) in fu for d in dates])
    fret, traded, _ = r252.fill(dates, fret, traded, sret, have)
    sig = signals(z)
    fit = (dates // 100 >= FIT259[0]) & (dates // 100 <= FIT259[1])
    if stage == "check":
        per = pd.Series((np.abs(np.where(traded, sig, 0.0)) > 0).sum(axis=1)[fit]).groupby(dates[fit] // 100).sum()
        share = float((per >= 20).mean())
        res = {"months": len(per), "share_months_20": share, "median_per_month": float(per.median()),
               "ok": share >= 0.9}  # fmt: skip
        save(OUT259 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT259 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        mk = r257.market_monthly(dates, *FIT259)
        rows = []
        for hold in GRID:
            m, x = r250.monthly(dates, r257.book(positions(sig, traded, hold), traded, fret, gross=stage == "gross"),
                                *FIT259)  # fmt: skip
            nm = np.array([mk[int(v)] for v in m])
            beta = float(np.cov(x, nm)[0, 1] / np.var(nm, ddof=1))
            s = summarise(m, x - beta * nm)
            rows.append({"hold": hold, **s, "beta": beta, "qualifies": r257.qualifies(s)})
            print(stage, hold, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "beta", round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT259 / "gross.json", [{"hold": q["hold"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in rows])  # fmt: skip
            return
        best = max((q for q in rows if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        save(OUT259 / "fit.json", {"grid": rows})
        save(OUT259 / "frozen.json", {"hold": None if best is None else best["hold"],
                                      "beta": None if best is None else best["beta"]})  # fmt: skip
    elif stage == "test":
        fz: dict[str, Any] = json.loads((OUT259 / "frozen.json").read_text())
        if fz["hold"] is None:
            raise SystemExit("nothing frozen")
        mk = r257.market_monthly(dates, *TEST259)
        p = positions(sig, traded, fz["hold"])
        m, x = r250.monthly(dates, r257.book(p, traded, fret), *TEST259)
        _, x15 = r250.monthly(dates, r257.book(p, traded, fret, 1.5), *TEST259)
        nm = np.array([mk[int(v)] for v in m])
        v = judge(m, x - fz["beta"] * nm, x15 - fz["beta"] * nm, ALPHA259)
        save(OUT259 / "test.json", {**fz, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
