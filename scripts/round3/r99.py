"""Round 99: big moves with and without news (docs/round99_plan.md), idea 186.

Round 10's long-short stock-futures book, scored at each monthly expiry by a share's last-20-day move beyond the Nifty
future times +1 if GDELT found more news about it than usual over the last 30 days and -1 if not (Chan 2003).

Usage: python r99.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r10
import r97
from r3common import ROOT
from r10 import Ctx10, Here, Idea10, grid

OUT99 = ROOT / "results" / "round99"
N_TESTS99 = 186  # 185 tests to round 98, 1 idea here
ALPHA99 = 0.05 / N_TESTS99
MOVE_DAYS, MIN_MOVE_DAYS = 20, 15
NEWS_DAYS, YEAR_DAYS = 30, 365


def move(c: Ctx10, sym: str, t: int) -> float:
    """The share's compounded return over the MOVE_DAYS days ending at t, less the market's; NaN if too few days."""
    x = c.cash.get(sym)
    if x is None or t + 1 < MOVE_DAYS:
        return math.nan
    r = x[t + 1 - MOVE_DAYS : t + 1]
    m = c.mkt[t + 1 - MOVE_DAYS : t + 1]
    ok = np.isfinite(r)
    if int(ok.sum()) < MIN_MOVE_DAYS:
        return math.nan
    return float(np.prod(1.0 + r[ok]) - np.prod(1.0 + m[ok]))


def news_flag(cnt: np.ndarray, yyyymmdd: int) -> float:
    """+1 if the last NEWS_DAYS days had more articles than the median 30-day count of the year before, -1 if not;
    NaN without a year of history or without any article in it."""
    recent = r97.window(cnt, yyyymmdd, NEWS_DAYS)
    year = r97.window(cnt, yyyymmdd, YEAR_DAYS - YEAR_DAYS % NEWS_DAYS, NEWS_DAYS)
    if recent is None or year is None or year.sum() < 1:
        return math.nan
    blocks = year.reshape(-1, NEWS_DAYS).sum(axis=1)
    return 1.0 if float(recent.sum()) > float(np.median(blocks)) else -1.0


def make_idea(c: Ctx10, news: dict[str, tuple[np.ndarray, np.ndarray]]) -> Idea10:
    def chan(h: Here, sym: str, q: dict[str, Any]) -> float:
        v = news.get(sym)
        if v is None:
            return math.nan
        return move(c, sym, h.t) * news_flag(v[0], int(c.days[h.t]))

    return Idea10(chan, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    news = r97.load_news(json.loads((r97.OUT97 / "name_map.json").read_text())["names"])
    idea = make_idea(c, news)
    if stage == "test":
        frozen = OUT99 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["chan"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT99, "chan", idea, ALPHA99, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
