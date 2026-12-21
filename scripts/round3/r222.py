"""Round 222: prospect theory value in stock futures (docs/round222_plan.md), idea 312.

Round 10's long-short stock-futures book, scored at each monthly expiry by the share's prospect theory value over its
60 whole calendar months before (Barberis, Mukherjee and Wang 2016); the highest PTV is sold and the lowest bought.

Usage: python r222.py check | fit | gross | test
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
from r10 import Ctx10, Here, Idea10, grid

OUT222 = ROOT / "results" / "round222"
N_TESTS222 = 312  # 311 tests to round 221, 1 idea here
ALPHA222 = 0.05 / N_TESTS222
MONTHS, MIN_MONTHS, MIN_DAYS = 60, 48, 15
ALPHA_V, LAMBDA, GAMMA, DELTA = 0.88, 2.25, 0.61, 0.69


def weight(p: float, g: float) -> float:
    return float(p**g / (p**g + (1 - p) ** g) ** (1 / g))


def ptv(x: np.ndarray) -> float:
    """Cumulative prospect theory value of equally likely outcomes x (Tversky and Kahneman 1992)."""
    n = len(x)
    losses = np.sort(x[x < 0])  # worst first
    gains = np.sort(x[x >= 0])[::-1]  # best first
    v = 0.0
    for i, r in enumerate(losses, start=1):
        v += (weight(i / n, DELTA) - weight((i - 1) / n, DELTA)) * (-LAMBDA * (-r) ** ALPHA_V)
    for j, r in enumerate(gains, start=1):
        v += (weight(j / n, GAMMA) - weight((j - 1) / n, GAMMA)) * r**ALPHA_V
    return float(v)


def monthly_returns(dates: np.ndarray, r: np.ndarray) -> dict[int, float]:
    """yyyymm -> compounded return, for months with at least MIN_DAYS finite days."""
    mo = dates // 100
    out = {}
    for m in np.unique(mo).tolist():
        x = r[mo == m]
        ok = np.isfinite(x)
        if ok.sum() >= MIN_DAYS:
            out[int(m)] = float(np.prod(1.0 + x[ok]) - 1.0)
    return out


def prev_months(yyyymm: int, k: int) -> list[int]:
    """The k calendar months before yyyymm, oldest first."""
    y, m = divmod(yyyymm, 100)
    out = []
    for _ in range(k):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(y * 100 + m)
    return out[::-1]


def make_idea(c: Ctx10) -> Idea10:
    dates, cash = r134.load_cash(c)
    mret = {s: monthly_returns(dates, r) for s, r in cash.items()}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        mr = mret.get(sym)
        if mr is None:
            return math.nan
        x = [mr[m] for m in prev_months(int(c.days[h.t]) // 100, MONTHS) if m in mr]
        if len(x) < MIN_MONTHS:
            return math.nan
        return -ptv(np.array(x))

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT222, "ptv", idea, ALPHA222, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT222 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT222 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT222, "ptv", idea, ALPHA222, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
