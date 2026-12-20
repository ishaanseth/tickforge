"""Round 104: shares linked in the news (docs/round104_plan.md), idea 191.

Round 10's long-short stock-futures book, scored at each monthly expiry by the 20-day excess returns of the shares that
were named in the same GDELT articles over the 12 whole months before.

Usage: python r104.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from typing import Any

import futbook
import r10
from r3common import ROOT
from r10 import Ctx10, Here, Idea10, grid
from r99 import move

OUT104 = ROOT / "results" / "round104"
PAIRS104 = ROOT / "data" / "gdelt104" / "pairs.tsv"
N_TESTS104 = 191  # 190 tests to round 103, 1 idea here
ALPHA104 = 0.05 / N_TESTS104
MIN_ARTICLES = 3
MIN_LINKS = 2

Monthly = dict[int, int]


def load_pairs(lines: list[str], names: dict[str, list[str]]) -> dict[tuple[str, str], Monthly]:
    """Pair -> {yyyymm: articles}, without pairs that share a name (one company listed twice)."""
    out: dict[tuple[str, str], Monthly] = {}
    for line in lines:
        a, b, s = line.rstrip("\n").split("\t")
        if set(names.get(a, [])) & set(names.get(b, [])):
            continue
        out[(a, b)] = {int(ym): int(c) for ym, c in (x.split(":") for x in s.split(","))}
    return out


def window(yyyymmdd: int) -> list[int]:
    """The 12 whole calendar months before the month of the day, as yyyymm."""
    y, m = divmod(yyyymmdd // 100, 100)
    out = []
    for _ in range(12):
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
        out.append(y * 100 + m)
    return out


def links(pairs: dict[tuple[str, str], Monthly], yyyymmdd: int) -> dict[str, dict[str, int]]:
    """Share -> {linked share: articles} for pairs with at least MIN_ARTICLES in the window."""
    months = window(yyyymmdd)
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for (a, b), byym in pairs.items():
        w = sum(byym.get(ym, 0) for ym in months)
        if w >= MIN_ARTICLES:
            out[a][b] = w
            out[b][a] = w
    return out


def linked_return(linked: dict[str, int], ret: dict[str, float]) -> float:
    got = [(w, ret[s]) for s, w in linked.items() if not math.isnan(ret.get(s, math.nan))]
    if len(got) < MIN_LINKS:
        return math.nan
    return sum(w * r for w, r in got) / sum(w for w, _ in got)


def make_idea(c: Ctx10, pairs: dict[tuple[str, str], Monthly]) -> Idea10:
    memo: dict[int, tuple[dict[str, dict[str, int]], dict[str, float]]] = {}

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        if h.t not in memo:
            lk = links(pairs, int(c.days[h.t]))
            memo[h.t] = (lk, {s: move(c, s, h.t) for s in {x for v in lk.values() for x in v}})
        lk, ret = memo[h.t]
        return linked_return(lk.get(sym, {}), ret)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    names = json.loads((ROOT / "results" / "round97" / "name_map.json").read_text())["names"]
    pairs = load_pairs(PAIRS104.read_text().splitlines(), names)
    idea = make_idea(c, pairs)
    if stage == "test":
        frozen = OUT104 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["linked"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT104, "linked", idea, ALPHA104, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
