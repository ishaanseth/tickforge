"""Round 145: drift after the price reaction to quarterly results (docs/round145_plan.md), idea 235.

Results dates are the first days of bursts of GDELT results news (round 144). Each stock is scored at a monthly expiry
by its share return less the Nifty futures' over the F&O days around its latest results date in the last 60 days
(Brandt, Kishore, Santa-Clara and Venkatachalam 2008). Higher is bought.

Usage: python r145.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r144
from r3common import ROOT, save
from r5common import to_date
from r10 import Ctx10, Here, Idea10, grid

OUT145 = ROOT / "results" / "round145"
N_TESTS145 = 235  # 234 tests to round 144, 1 idea here
ALPHA145 = 0.05 / N_TESTS145
QUIET, RECENT, MIN_DAYS = 30, 60, 2


def results_dates(rows: list[tuple[int, int, float]]) -> list[int]:
    """Days with results news and none on the QUIET days before."""
    out, last = [], None
    for d, _, _ in rows:
        if last is None or (to_date(d) - to_date(last)).days > QUIET:
            out.append(d)
        last = d
    return out


def announcement_return(days: np.ndarray, share: np.ndarray, mkt: np.ndarray, d: int) -> tuple[float, int]:
    """(share less market return over the window around D, index of the window's last F&O day); NaN if too few."""
    i = int(np.searchsorted(days, d, side="left"))  # first F&O day on or after D
    lo = i - 1  # the last F&O day before D, the window's first day
    hi = i + 1 if i < len(days) and int(days[i]) == d else i  # the first F&O day after D
    if lo < 0 or hi >= len(days):
        return math.nan, -1
    w = slice(lo, hi + 1)
    s, m = share[w], mkt[w]
    ok = np.isfinite(s)
    if ok.sum() < MIN_DAYS:
        return math.nan, -1
    return float(np.prod(1 + s[ok]) - np.prod(1 + m[ok])), hi


def make_idea(c: Ctx10, tone: r144.Tone) -> Idea10:
    dates = {s: results_dates(rows) for s, rows in tone.items()}
    cache: dict[tuple[str, int], tuple[float, int]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        share = c.cash.get(sym)
        if share is None or sym not in dates:
            return math.nan
        t0 = to_date(int(c.days[h.t]))
        best = math.nan
        for d in dates[sym]:
            if not 0 <= (t0 - to_date(d)).days <= RECENT:
                continue
            if (sym, d) not in cache:
                cache[(sym, d)] = announcement_return(c.days, share, c.mkt, d)
            v, end = cache[(sym, d)]
            if end != -1 and end <= h.t and math.isfinite(v):
                best = v  # the latest qualifying date wins, since dates are in order
        return best

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    lines = r144.DATA144.read_text().splitlines()
    if stage == "test":
        lines += r144.DATA144T.read_text().splitlines()
    idea = make_idea(c, r144.load_tone(lines))
    if stage == "check":
        res = futbook.run("check", OUT145, "results_reaction", idea, ALPHA145, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT145 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT145 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT145, "results_reaction", idea, ALPHA145, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
