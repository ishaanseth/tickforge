"""Round 96: attention on Wikipedia (docs/round96_plan.md), ideas 181 and 182.

Round 10's long-short stock-futures book, scored at each monthly expiry by the daily page views of each company's
English Wikipedia article (desktop and mobile web), read from whole UTC days before the expiry day and traded at the
next close. Idea 181 is the attention shock (last 7 days against the 56 before), with a side to buy; idea 182 buys the
least looked-up shares.

The page views come from `bigquery-public-data.wikipedia.pageviews_YYYY`; `wikibq.py` holds the query and writes
`data/wiki/pageviews_YYYY.tsv` (title, then `yyyymmdd:views` pairs).

Usage: python r96.py check | fit | gross | test  shock|neglect
"""

from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT
from r10 import Here, Idea10, grid

OUT96 = ROOT / "results" / "round96"
WIKI = ROOT / "data" / "wiki"
N_TESTS96 = 182  # 180 tests to round 95, 2 ideas here
ALPHA96 = 0.05 / N_TESTS96
SHOCK_DAYS, BASE_DAYS, MIN_BASE = 7, 56, 5.0
LEVEL_DAYS, MIN_SEEN = 60, 30
START = dt.date(2016, 4, 1)


def day_index(d: dt.date) -> int:
    return (d - START).days


def load_views(title_map: dict[str, list[str]], wiki: Path = WIKI) -> tuple[dict[str, np.ndarray], int]:
    """Symbol -> daily views from START (summed over its titles; a day with no row had no views), and the number of
    days covered."""
    per_title: dict[str, dict[int, int]] = {}
    last = -1
    for f in sorted(wiki.glob("pageviews_*.tsv")):
        for line in f.read_text().splitlines():
            title, s = line.split("\t")
            dst = per_title.setdefault(title, {})
            for pair in s.split(","):
                d, v = pair.split(":")
                i = day_index(dt.date(int(d[:4]), int(d[4:6]), int(d[6:])))
                if i >= 0:
                    dst[i] = dst.get(i, 0) + int(v)
                    last = max(last, i)
    n = last + 1
    out: dict[str, np.ndarray] = {}
    for sym, titles in title_map.items():
        a = np.zeros(n)
        for t in titles:
            for k, n_views in per_title.get(t, {}).items():
                a[k] += n_views
        out[sym] = a
    return out, n


def window(views: np.ndarray, yyyymmdd: int, days: int, skip: int = 0) -> np.ndarray | None:
    """The `days` whole UTC days ending `skip` days before the day before `yyyymmdd`; None if not all covered."""
    d = dt.date(yyyymmdd // 10000, yyyymmdd // 100 % 100, yyyymmdd % 100)
    hi = day_index(d) - skip  # exclusive: day d itself is not yet over at the close
    lo = hi - days
    if lo < 0 or hi > len(views):
        return None
    return views[lo:hi]


def shock_score(views: np.ndarray, yyyymmdd: int) -> float:
    recent = window(views, yyyymmdd, SHOCK_DAYS)
    base = window(views, yyyymmdd, BASE_DAYS, SHOCK_DAYS)
    if recent is None or base is None or base.mean() < MIN_BASE:
        return math.nan
    return math.log1p(float(recent.mean())) - math.log1p(float(np.median(base)))


def neglect_score(views: np.ndarray, yyyymmdd: int) -> float:
    w = window(views, yyyymmdd, LEVEL_DAYS)
    if w is None or int((w > 0).sum()) < MIN_SEEN:
        return math.nan
    return -math.log1p(float(w.mean()))


def make_ideas(views: dict[str, np.ndarray]) -> dict[str, Idea10]:
    def shock(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = views.get(sym)
        if v is None:
            return math.nan
        s = shock_score(v, int(h.c.days[h.t]))
        return s if q["side"] == "high" else -s

    def neglect(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = views.get(sym)
        return math.nan if v is None else neglect_score(v, int(h.c.days[h.t]))

    return {
        "shock": Idea10(shock, grid(side=("high", "low"), n=(10, 20)), ("side",)),
        "neglect": Idea10(neglect, grid(n=(10, 20))),
    }


def main(stage: str, name: str) -> None:
    tmap = json.loads((OUT96 / "title_map.json").read_text())
    views, _ = load_views(tmap)
    idea = make_ideas(views)[name]
    c = r10.load10()
    out = OUT96 / name
    if stage == "test":
        frozen = out / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())[name]:
            print("nothing frozen")
            return
    res = futbook.run(stage, out, name, idea, ALPHA96, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2] if len(sys.argv) > 2 else "shock")
