"""Round 100: selling options on shares in the news (docs/round100_plan.md), idea 187.

Round 12's delta-hedged short at-the-money straddles, on the k shares whose Wikipedia page views jumped most in the
week before each monthly expiry (round 96's attention shock).

Usage: python r100.py fit
"""

from __future__ import annotations

import json
import math
import sys

import numpy as np
import r10
import r12
import r96
from r3common import ROOT, Point, save
from r10 import Period10

OUT100 = ROOT / "results" / "round100"
N_TESTS100 = 187  # 186 tests to round 99, 1 idea here
ALPHA100 = 0.05 / N_TESTS100


def make_idea(views: dict[str, np.ndarray]) -> r12.Idea12:
    def attention_straddles(r: r12.Run12, p: Period10, q: Point) -> r12.Row | None:
        k = int(q["k"])
        d = int(r.c.days[p.signal])
        sc = {s: r96.shock_score(views[s], d) for s in r12.universe(r.c, p) if s in views}
        ranked = sorted(((v, s) for s, v in sc.items() if math.isfinite(v)), key=lambda x: (-x[0], x[1]))
        return r12._short_book(r, p, [s for _, s in ranked[:k]], k)

    return r12.Idea12(attention_straddles, r12.grid(k=(10, 20)))


def main(stage: str) -> None:
    OUT100.mkdir(parents=True, exist_ok=True)
    views, _ = r96.load_views(json.loads((r96.OUT96 / "title_map.json").read_text()))
    idea = make_idea(views)
    c = r10.load10()
    ps = r12.periods12(c)
    run = r12.Run12(c, r12.load_book(c, ps), r12.Costs(), {})
    ideas = {"attention_straddles": idea}
    if stage in ("fit", "gross"):
        if stage == "gross":
            run = r12.Run12(c, run.book, r12.Costs(scale=0.0), {})
        res = r12.fit12("attention_straddles", run, ps, ideas)
        save(OUT100 / f"{stage}.json", res)
        for g in res["grid"]:
            print(stage, g["k"], round(g["ann_return"], 4), round(g["t_nw"], 2), g["years_up"], g["years"],
                  g["skipped"], g["qualifies"])  # fmt: skip
        if stage == "fit":
            fz = res["frozen"]
            keep = ("k", "beta", "sharpe", "t_nw", "ann_return")
            save(OUT100 / "frozen.json", {"attention_straddles": None if fz is None else {k: fz[k] for k in keep}})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
