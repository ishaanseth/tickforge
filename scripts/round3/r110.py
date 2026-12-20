"""Round 110: credit-rating news (docs/round110_plan.md), idea 197.

Round 10's long-short stock-futures book, scored at each monthly expiry by the mean tone of GDELT articles naming the
company and a rating agency on the 30 whole UTC days before. Data: the GDELT Project.

Usage: python r110.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT
from r5common import to_date
from r10 import Ctx10, Here, Idea10, grid

OUT110 = ROOT / "results" / "round110"
DATA110 = ROOT / "data" / "gdelt110" / "ratings.tsv"
N_TESTS110 = 197  # 196 tests to round 109, 1 idea here
ALPHA110 = 0.05 / N_TESTS110
DAYS = 30

News = dict[str, list[tuple[int, int, float]]]


def load_news(lines: list[str]) -> News:
    out: News = {}
    for line in lines:
        s, days = line.rstrip("\n").split("\t")
        rows = []
        for x in days.split(","):
            d, c, t = x.split(":")
            rows.append((int(d), int(c), float(t)))
        out[s] = rows
    return out


def rating_tone(rows: list[tuple[int, int, float]], day: int) -> float:
    """Article-weighted mean tone on the DAYS whole UTC days before the day; NaN with no articles."""
    d0 = to_date(day)
    n = w = 0.0
    for d, c, t in rows:
        age = (d0 - to_date(d)).days
        if 1 <= age <= DAYS:
            n += c
            w += c * t
    return w / n if n > 0 else math.nan


def make_idea(news: News, c: Ctx10) -> Idea10:
    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        rows = news.get(sym)
        return math.nan if rows is None else rating_tone(rows, int(c.days[h.t]))

    return Idea10(score, grid(n=(5, 10)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(load_news(DATA110.read_text().splitlines()), c)
    if stage == "check":
        ps = [p for p in r10.periods10(c) if r10.FIT10[0] <= p.month <= r10.FIT10[1]]
        counts = [len(r10.scores(c, p, idea, idea.grid[0])) for p in ps]
        chk = {"fit_periods": len(ps), "stocks_median": float(np.median(counts)), "stocks_min": int(min(counts)),
               "periods_below_20": sum(1 for n in counts if n < 20),
               "periods_below_40": sum(1 for n in counts if n < 40)}  # fmt: skip
        OUT110.mkdir(parents=True, exist_ok=True)
        (OUT110 / "data_check.json").write_text(json.dumps(chk, indent=1) + "\n")
        print(chk)
        return
    chk = json.loads((OUT110 / "data_check.json").read_text())
    n_fit = int(chk["fit_periods"])
    keep = [q for q in idea.grid if chk[f"periods_below_{4 * int(q['n'])}"] <= 0.10 * n_fit]  # plan: drop that N
    idea = Idea10(idea.score, keep)
    if stage == "test":
        frozen = OUT110 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["ratings"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT110, "ratings", idea, ALPHA110, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
