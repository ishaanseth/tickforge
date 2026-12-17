"""Round 13: round 12's short straddles with fewer trades, re-hedged weekly or not at all.

Uses round 12's data, periods, books, costs, fit and test exactly (docs/round13_plan.md). Two ideas,
each on four points: the short straddles on the 20 or 50 most-traded stocks, and the 10 or 20
dearest options, with the delta hedge re-set once a week or never.

Usage: python r13.py fit | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import r10
import r12
from r3common import ROOT, save
from r12 import Costs, Idea12, Run12, dearest, grid, short_straddles

OUT13 = ROOT / "results" / "round13"
N_TESTS13 = 71  # 69 tests in rounds 1 to 12 and the fund test, 2 ideas here
ALPHA13 = 0.05 / N_TESTS13
HEDGES = ("weekly", "none")

IDEAS13: dict[str, Idea12] = {
    "cheaper_straddles": Idea12(short_straddles, grid(k=(20, 50), hedge=HEDGES)),
    "cheaper_dearest": Idea12(dearest, grid(k=(10, 20), hedge=HEDGES)),
}
LABELS13 = {
    "cheaper_straddles": "70. Short straddles, traded less",
    "cheaper_dearest": "71. Dearest options, traded less",
}


def freeze(name: str, res: dict[str, Any]) -> dict[str, Any] | None:
    fz = res["frozen"]
    if fz is None:
        return None
    keys = list(IDEAS13[name].grid[0])
    return {"params": keys, **{k: fz[k] for k in keys}, "beta": fz["beta"], "sharpe": fz["sharpe"],
            "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip


def main(stage: str) -> None:
    OUT13.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r12.periods12(c)
    run = Run12(c, r12.load_book(c, ps), Costs(), {})
    if stage == "fit":
        frozen = {}
        for name in IDEAS13:
            res = r12.fit12(name, run, ps, IDEAS13)
            save(OUT13 / f"{name}_fit.json", res)
            frozen[name] = freeze(name, res)
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen[name])
        save(OUT13 / "frozen.json", frozen)
    elif stage == "test":
        frozen = json.loads((OUT13 / "frozen.json").read_text())
        for name, rule in frozen.items():
            if rule is None:
                continue
            res = r12.test12(name, rule, run, ps, IDEAS13, ALPHA13)
            save(OUT13 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
