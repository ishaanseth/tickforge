"""Round 106: selling index straddles over weekends (docs/round106_plan.md), idea 193.

Round 105's overnight straddle, held only over nights that span 3 or more calendar days.

Usage: python r106.py check | fit | test
"""

from __future__ import annotations

import json
import sys
from itertools import pairwise
from typing import Any

from r3common import ROOT, save, summarise
from r5common import to_date
from r105 import FIT105, SYMBOLS, TEST105, DayBook, Night, load105, monthly, night, qualifies

OUT106 = ROOT / "results" / "round106"
N_TESTS106 = 193  # 192 tests to round 105, 1 idea here
ALPHA106 = 0.05 / N_TESTS106
MIN_GAP = 3
MIN_COVER = 0.8


def long_night(d0: int, d1: int) -> bool:
    return (to_date(d1) - to_date(d0)).days >= MIN_GAP


def weekend_nights(sym: str, days: list[int], book: dict[int, DayBook], scale: float = 1.0) -> list[Night]:
    out = []
    for d0, d1 in pairwise(days):
        if long_night(d0, d1):
            n = night(sym, d0, book[d0], book[d1], scale)
            if n is not None:
                out.append(n)
    return out


def main(stage: str) -> None:
    days, book = load105()
    OUT106.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        want = [d0 for d0, d1 in pairwise(days) if long_night(d0, d1) and FIT105[0] <= d0 // 100 <= FIT105[1]]
        res = {}
        for sym in SYMBOLS:
            ns = [n for n in weekend_nights(sym, days, book) if FIT105[0] <= n.day // 100 <= FIT105[1]]
            res[sym] = {"fit_nights": len(want), "trades": len(ns), "cover": len(ns) / len(want)}
            res[sym]["ok"] = res[sym]["cover"] >= MIN_COVER
        save(OUT106 / "data_check.json", res)
        print(json.dumps(res))
    elif stage == "fit":
        check = json.loads((OUT106 / "data_check.json").read_text())
        grid, gross = [], []
        for sym in SYMBOLS:
            if not check[sym]["ok"]:
                continue
            ns = weekend_nights(sym, days, book)
            s = summarise(*monthly(ns, *FIT105))
            grid.append({"symbol": sym, **{k: v for k, v in s.items() if k != "monthly"}, "qualifies": qualifies(s)})
            g = summarise(*monthly(ns, *FIT105, gross=True))
            gross.append({"symbol": sym, **{k: v for k, v in g.items() if k != "monthly"}})
        save(OUT106 / "fit.json", {"grid": grid})
        save(OUT106 / "gross.json", {"grid": gross})
        ok = [g for g in grid if g["qualifies"]]
        frozen = max(ok, key=lambda g: g["sharpe"])["symbol"] if ok else None
        save(OUT106 / "frozen.json", {"straddle": frozen})
        print(json.dumps({"fit": grid, "gross": gross, "frozen": frozen})[:4000])
    elif stage == "test":
        sym = json.loads((OUT106 / "frozen.json").read_text())["straddle"]
        if not sym:
            print("nothing frozen")
            return
        ns = weekend_nights(sym, days, book)
        s = summarise(*monthly(ns, *TEST105))
        s2 = summarise(*monthly(weekend_nights(sym, days, book, 2.0), *TEST105))
        out: dict[str, Any] = {"symbol": sym, **s, "bar": ALPHA106,
               "passes": bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA106),
               "twice_costs": {k: s2[k] for k in ("ann_return", "t_nw", "p_one_sided")},
               "2021_2023": summarise(*monthly(ns, 202101, 202312))["ann_return"],
               "2024_on": summarise(*monthly(ns, 202401, 202612))["ann_return"]}  # fmt: skip
        save(OUT106 / "test.json", out)
        print(json.dumps({k: v for k, v in out.items() if k != "monthly"}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
