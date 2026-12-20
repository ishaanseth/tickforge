"""Round 98: fading retail enthusiasm (docs/round98_plan.md), idea 185.

Round 10's long-short stock-futures book, scored at each monthly expiry by the average percentile rank of three
measures of how keen people were on a share: its overnight moves (round 28), its Wikipedia attention shock (round 96)
and the rise in its news tone (round 97). The least keen shares are bought and the keenest sold.

Usage: python r98.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import futbook
import numpy as np
import r8
import r10
import r28
import r96
import r97
from r3common import ROOT
from r10 import Ctx10, Here, Idea10, grid

OUT98 = ROOT / "results" / "round98"
N_TESTS98 = 185  # 184 tests to round 97, 1 idea here
ALPHA98 = 0.05 / N_TESTS98
MIN_PARTS = 2


def ranks(raw: dict[str, float]) -> dict[str, float]:
    """Percentile ranks in [0, 1] of the finite values, ties by symbol; 0.5 for a single value."""
    items = sorted(((v, s) for s, v in raw.items() if math.isfinite(v)), key=lambda x: (x[0], x[1]))
    n = len(items)
    if n == 0:
        return {}
    if n == 1:
        return {items[0][1]: 0.5}
    return {s: i / (n - 1) for i, (_, s) in enumerate(items)}


def combine(parts: list[dict[str, float]], min_parts: int = MIN_PARTS) -> dict[str, float]:
    """The average rank of each share over the parts it has, if it has at least min_parts."""
    rs = [ranks(p) for p in parts]
    syms = set().union(*rs) if rs else set()
    out = {}
    for s in syms:
        got = [r[s] for r in rs if s in r]
        if len(got) >= min_parts:
            out[s] = float(np.mean(got))
    return out


def make_idea(c: Ctx10, on: dict[str, np.ndarray], dates: np.ndarray, views: dict[str, np.ndarray],
              news: dict[str, tuple[np.ndarray, np.ndarray]]) -> Idea10:  # fmt: skip
    q_low = {"side": "low"}
    overnight = r28.make_idea(on, dates).score
    cache: dict[int, dict[str, float]] = {}

    def score_day(h: Here) -> dict[str, float]:
        if h.t not in cache:
            d = int(c.days[h.t])
            syms = sorted(c.fut[h.t])
            p_on = {s: overnight(h, s, q_low) for s in syms}
            p_at = {s: -r96.shock_score(views[s], d) for s in syms if s in views}
            p_to = {s: -r97.tone_score(*news[s], d) for s in syms if s in news}
            cache[h.t] = combine([p_on, p_at, p_to])
        return cache[h.t]

    def fade(h: Here, sym: str, q: dict[str, Any]) -> float:
        return score_day(h).get(sym, math.nan)

    return Idea10(fade, grid(n=(10, 20)))


def build() -> tuple[Ctx10, Idea10]:
    c = r10.load10()
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    on = r28.overnight_by_symbol(dates, fno)
    views, _ = r96.load_views(json.loads((r96.OUT96 / "title_map.json").read_text()))
    news = r97.load_news(json.loads((r97.OUT97 / "name_map.json").read_text())["names"])
    return c, make_idea(c, on, dates, views, news)


def main(stage: str) -> None:
    c, idea = build()
    if stage == "test":
        frozen = OUT98 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["fade"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT98, "fade", idea, ALPHA98, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
