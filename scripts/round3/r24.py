"""Round 24: last month's winners on NSE shares, one fixed rule (docs/round24_plan.md), idea 88.

Round 8's machine. At each month end, buy the 40 of the 200 most traded shares that rose most over the month
just ended, hedged with Nifty futures. Round 8's losers score with its sign turned around.

Usage: python r24.py fit | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r8
import r18
from r3common import ROOT, Point, save
from r8 import Idea8, Panel, Signals

OUT24 = ROOT / "results" / "round24"
N_TESTS24 = 88  # 87 tests in rounds 1 to 23 and the fund test, 1 rule here
ALPHA24 = 0.05 / N_TESTS24
RULE24: Point = {"n": 40}


def winners(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    out: np.ndarray = -r8.losers(p, s, t, q)
    return out


IDEAS24: dict[str, Idea8] = {"winners": Idea8(winners, [RULE24])}


def main(stage: str) -> None:
    OUT24.mkdir(parents=True, exist_ok=True)
    r18.IDEAS18, r18.OUT18, r18.ALPHA18 = IDEAS24, OUT24, ALPHA24  # round 18's fit and test code, this round's rule
    p = r8.load()
    s = r8.signals(p)
    if stage == "fit":  # a description only: the rule was chosen after seeing round 8's fit years
        res = r18.fit18("winners", p, s)
        row: dict[str, Any] = res["grid"][0]
        save(OUT24 / "fit.json", {**res, "note": "description only; the rule is frozen whatever it shows"})
        frozen = {**RULE24, "params": list(RULE24), "beta": row["beta"]}
        save(OUT24 / "frozen.json", {"winners": frozen})
        print({k: row[k] for k in ("ann_return", "t_nw", "years_up", "years", "beta", "turnover", "before_costs")})
    elif stage == "test":
        rule = json.loads((OUT24 / "frozen.json").read_text())["winners"]
        if {k: rule[k] for k in RULE24} != RULE24:
            raise SystemExit("frozen rule differs from the plan")
        res = r18.test18("winners", rule, p, s)
        save(OUT24 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print({k: res[k] for k in ("raw_ann_return", "turnover", "held")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
