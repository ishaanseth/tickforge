"""Round 150: sensitivity to India VIX (docs/round150_plan.md), idea 240.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus the share's coefficient on the daily
change in India VIX in a regression of its daily returns on the Nifty's return and that change over the last w days
(Ang, Hodrick, Xing and Zhang 2006). Higher is bought.

Usage: python r150.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r134
from r3common import ROOT, save
from r5common import read
from r10 import Ctx10, Here, Idea10, grid

OUT150 = ROOT / "results" / "round150"
N_TESTS150 = 240  # 239 tests to round 149, 1 idea here
ALPHA150 = 0.05 / N_TESTS150
MIN_SHARE = 0.8


def market_on(dates: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The Nifty's daily return and India VIX's daily change / 100 on the share calendar (NaN where unknown)."""
    out = []
    for name in ("nifty", "vix"):
        d, _, cl = read(name)
        s = dict(zip(d.tolist(), cl.tolist(), strict=True))
        lvl = np.array([s.get(int(x), np.nan) for x in dates], dtype=float)
        ch = np.full(len(dates), np.nan)
        if name == "nifty":
            ch[1:] = lvl[1:] / lvl[:-1] - 1
        else:
            ch[1:] = (lvl[1:] - lvl[:-1]) / 100
        out.append(ch)
    return out[0], out[1]


def vix_beta(r: np.ndarray, m: np.ndarray, v: np.ndarray, w: int) -> float:
    """The VIX coefficient of r on (1, m, v) over the given w days; NaN with under MIN_SHARE of them usable."""
    ok = np.isfinite(r) & np.isfinite(m) & np.isfinite(v)
    if len(r) < w or ok.sum() < MIN_SHARE * w:
        return math.nan
    x = np.column_stack([np.ones(int(ok.sum())), m[ok], v[ok]])
    coef, _, rank, _ = np.linalg.lstsq(x, r[ok], rcond=None)
    return float(coef[2]) if rank == 3 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    mkt, dvix = market_on(dates)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        r = cash.get(sym)
        w = int(q["w"])
        if r is None:
            return math.nan
        end = int(np.searchsorted(dates, int(c.days[h.t]), side="right"))
        if end < w:
            return math.nan
        b = vix_beta(r[end - w : end], mkt[end - w : end], dvix[end - w : end], w)
        return -b if math.isfinite(b) else math.nan

    return Idea10(score, grid(n=(10, 20), w=(21, 63)), keys=("w",))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT150, "vix beta", idea, ALPHA150, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT150 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT150 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT150, "vix beta", idea, ALPHA150, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
