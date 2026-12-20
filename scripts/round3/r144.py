"""Round 144: the tone of quarterly-results news (docs/round144_plan.md), idea 234.

Round 10's long-short stock-futures book, scored at each monthly expiry by the article-weighted mean GDELT tone of a
company's quarterly-results news over whole UTC days 1 to 90 before (after Tetlock, Saar-Tsechansky and Macskassy
2008). Higher is bought. Data: the GDELT Project.

Usage: python r144.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import r10
from r3common import ROOT, save
from r5common import to_date
from r10 import Ctx10, Here, Idea10, grid

OUT144 = ROOT / "results" / "round144"
DATA144 = ROOT / "data" / "gdelt144" / "results.tsv"
DATA144T = ROOT / "data" / "gdelt144" / "results_test.tsv"
N_TESTS144 = 234  # 233 tests to round 143, 1 idea here
ALPHA144 = 0.05 / N_TESTS144
WINDOW, MIN_ARTICLES = 90, 3

Tone = dict[str, list[tuple[int, int, float]]]  # symbol -> (yyyymmdd, articles, mean tone)


def load_tone(lines: list[str]) -> Tone:
    out: Tone = {}
    for line in lines:
        if not line.strip():
            continue
        s, days = line.rstrip("\n").split("\t")
        rows = []
        for x in days.split(","):
            d, c, t = x.split(":")
            rows.append((int(d), int(c), float(t)))
        out.setdefault(s, []).extend(rows)
    return {s: sorted(v) for s, v in out.items()}


def mean_tone(rows: list[tuple[int, int, float]], day: int) -> float:
    """Article-weighted mean tone on whole UTC days 1 to WINDOW before `day`; NaN with fewer than MIN_ARTICLES."""
    d0 = to_date(day)
    n, s = 0, 0.0
    for d, c, t in rows:
        if 1 <= (d0 - to_date(d)).days <= WINDOW:
            n += c
            s += c * t
    return s / n if n >= MIN_ARTICLES else math.nan


def make_idea(c: Ctx10, tone: Tone) -> Idea10:
    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        rows = tone.get(sym)
        return math.nan if rows is None else mean_tone(rows, int(c.days[h.t]))

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    lines = DATA144.read_text().splitlines()
    if stage == "test":
        lines += DATA144T.read_text().splitlines()
    idea = make_idea(c, load_tone(lines))
    if stage == "check":
        res = futbook.run("check", OUT144, "results_tone", idea, ALPHA144, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT144 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT144 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT144, "results_tone", idea, ALPHA144, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
