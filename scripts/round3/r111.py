"""Round 111: news with regulators and investigators (docs/round111_plan.md), idea 198.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus the share of a company's GDELT
articles on the 30 whole UTC days before that also name a regulator or investigator. Data: the GDELT Project.

Usage: python r111.py check | fit | gross | test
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

OUT111 = ROOT / "results" / "round111"
DATA111 = ROOT / "data" / "gdelt111" / "enforce.tsv"
N_TESTS111 = 198  # 197 tests to round 110, 1 idea here
ALPHA111 = 0.05 / N_TESTS111
DAYS, MIN_ARTICLES, TIE = 30, 5, 1e-4

News = dict[str, list[tuple[int, int, int]]]


def load_news(lines: list[str]) -> News:
    out: News = {}
    for line in lines:
        s, days = line.rstrip("\n").split("\t")
        out[s] = [(int(d), int(c), int(e)) for d, c, e in (x.split(":") for x in days.split(","))]
    return out


def enforce_score(rows: list[tuple[int, int, int]], day: int) -> float:
    d0 = to_date(day)
    a = e = 0
    for d, c, ce in rows:
        if 1 <= (d0 - to_date(d)).days <= DAYS:
            a += c
            e += ce
    if a < MIN_ARTICLES:
        return math.nan
    return -e / a + TIE * math.log(a)


def make_idea(news: News, c: Ctx10) -> Idea10:
    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        rows = news.get(sym)
        return math.nan if rows is None else enforce_score(rows, int(c.days[h.t]))

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(load_news(DATA111.read_text().splitlines()), c)
    if stage == "check":
        ps = [p for p in r10.periods10(c) if r10.FIT10[0] <= p.month <= r10.FIT10[1]]
        counts = [len(r10.scores(c, p, idea, idea.grid[0])) for p in ps]
        chk = {"fit_periods": len(ps), "stocks_median": float(np.median(counts)), "stocks_min": int(min(counts)),
               "periods_below_40": sum(1 for n in counts if n < 40),
               "periods_below_80": sum(1 for n in counts if n < 80)}  # fmt: skip
        OUT111.mkdir(parents=True, exist_ok=True)
        (OUT111 / "data_check.json").write_text(json.dumps(chk, indent=1) + "\n")
        print(chk)
        return
    chk = json.loads((OUT111 / "data_check.json").read_text())
    n_fit = int(chk["fit_periods"])
    keep = [q for q in idea.grid if chk[f"periods_below_{4 * int(q['n'])}"] <= 0.10 * n_fit]  # plan: drop that N
    idea = Idea10(idea.score, keep)
    if stage == "test":
        frozen = OUT111 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["enforce"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT111, "enforce", idea, ALPHA111, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
