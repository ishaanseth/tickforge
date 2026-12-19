"""Round 97: company news from GDELT (docs/round97_plan.md), ideas 183 and 184.

Round 10's long-short stock-futures book, scored at each monthly expiry by the news GDELT's Global Knowledge Graph
finds about each company: the change in its article-weighted tone (idea 183, with a side to buy) and how little news
it had (idea 184). Only whole UTC days before the expiry day are read, and trades are at the next close.

The news comes from `gdelt-bq.gdeltv2.gkg_partitioned` (`gdeltbq.py` holds the query) and is kept in
`data/gdelt97/gkg_*.tsv`: a matched name, then `yyyymmdd:articles:tone` triples. Data: GDELT Project.

Usage: python r97.py check | fit | gross | test  tone|quiet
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

OUT97 = ROOT / "results" / "round97"
GDELT = ROOT / "data" / "gdelt97"
N_TESTS97 = 184  # 182 tests to round 96, 2 ideas here
ALPHA97 = 0.05 / N_TESTS97
TONE_DAYS, TONE_BASE, MIN_RECENT, MIN_BASE = 30, 180, 5, 10
QUIET_DAYS, SEEN_DAYS = 60, 365
START97 = dt.date(2015, 1, 1)  # GDELT 2 begins in February 2015


def day_index(d: dt.date) -> int:
    return (d - START97).days


def window(a: np.ndarray, yyyymmdd: int, days: int, skip: int = 0) -> np.ndarray | None:
    """As round 96's window, counted from START97."""
    d = dt.date(yyyymmdd // 10000, yyyymmdd // 100 % 100, yyyymmdd % 100)
    hi = day_index(d) - skip
    lo = hi - days
    if lo < 0 or hi > len(a):
        return None
    return a[lo:hi]


def load_news(names: dict[str, list[str]], src: Path = GDELT) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Symbol -> (daily articles, daily sum of tone times articles) from START97, summed over its names."""
    per_name: dict[str, dict[int, tuple[int, float]]] = {}
    last = -1
    for f in sorted(src.glob("gkg_*.tsv")):
        for line in f.read_text().splitlines():
            name, s = line.split("\t")
            dst = per_name.setdefault(name, {})
            for trip in s.split(","):
                d, c, t = trip.split(":")
                i = day_index(dt.date(int(d[:4]), int(d[4:6]), int(d[6:])))
                if i >= 0:
                    n0, w0 = dst.get(i, (0, 0.0))
                    dst[i] = (n0 + int(c), w0 + int(c) * float(t))
                    last = max(last, i)
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for sym, ns in names.items():
        cnt, wt = np.zeros(last + 1), np.zeros(last + 1)
        for nm in ns:
            for k, (n_art, w_tone) in per_name.get(nm, {}).items():
                cnt[k] += n_art
                wt[k] += w_tone
        out[sym] = (cnt, wt)
    return out


def tone_score(cnt: np.ndarray, wt: np.ndarray, yyyymmdd: int) -> float:
    rc, rw = window(cnt, yyyymmdd, TONE_DAYS), window(wt, yyyymmdd, TONE_DAYS)
    bc, bw = window(cnt, yyyymmdd, TONE_BASE, TONE_DAYS), window(wt, yyyymmdd, TONE_BASE, TONE_DAYS)
    if rc is None or rw is None or bc is None or bw is None:
        return math.nan
    nr, nb = float(rc.sum()), float(bc.sum())
    if nr < MIN_RECENT or nb < MIN_BASE:
        return math.nan
    return float(rw.sum()) / nr - float(bw.sum()) / nb


def quiet_score(cnt: np.ndarray, yyyymmdd: int) -> float:
    recent = window(cnt, yyyymmdd, QUIET_DAYS)
    seen = window(cnt, yyyymmdd, SEEN_DAYS, QUIET_DAYS)
    if recent is None or seen is None or seen.sum() < 1:
        return math.nan
    return -math.log1p(float(recent.sum()))


def make_ideas(news: dict[str, tuple[np.ndarray, np.ndarray]]) -> dict[str, Idea10]:
    def tone(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = news.get(sym)
        if v is None:
            return math.nan
        s = tone_score(v[0], v[1], int(h.c.days[h.t]))
        return s if q["side"] == "high" else -s

    def quiet(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = news.get(sym)
        return math.nan if v is None else quiet_score(v[0], int(h.c.days[h.t]))

    return {
        "tone": Idea10(tone, grid(side=("high", "low"), n=(10, 20)), ("side",)),
        "quiet": Idea10(quiet, grid(n=(10, 20))),
    }


def main(stage: str, name: str) -> None:
    names = json.loads((OUT97 / "name_map.json").read_text())["names"]
    idea = make_ideas(load_news(names))[name]
    c = r10.load10()
    out = OUT97 / name
    if stage == "test":
        frozen = out / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())[name]:
            print("nothing frozen")
            return
    if stage == "check":
        # the plan checks both N, so count the scored shares that could be held against 4 x 20
        ps = [p for p in r10.periods10(c) if r10.FIT10[0] <= p.month <= r10.FIT10[1]]
        counts = [len(r10.scores(c, p, idea, idea.grid[0])) for p in ps]
        chk = {"fit_periods": len(ps), "stocks_median": float(np.median(counts)), "stocks_min": int(min(counts)),
               "periods_below_40": sum(1 for n in counts if n < 40),
               "periods_below_80": sum(1 for n in counts if n < 80)}  # fmt: skip
        out.mkdir(parents=True, exist_ok=True)
        (out / "data_check.json").write_text(json.dumps(chk, indent=1) + "\n")
        print(chk)
        return
    res = futbook.run(stage, out, name, idea, ALPHA97, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2] if len(sys.argv) > 2 else "tone")
