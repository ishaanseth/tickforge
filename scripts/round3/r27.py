"""Round 27: round 26's delivery rule at N = 20, fixed after its fit and tested once (docs/round27_plan.md).

Usage: python r27.py freeze | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import r10
from r3common import ROOT, Point, save
from r26 import OUT26, setup26

OUT27 = ROOT / "results" / "round27"
N_TESTS27 = 91  # 90 tests in rounds 1 to 26 and the fund test, 1 here
ALPHA27 = 0.05 / N_TESTS27
RULE27: Point = {"n": 20}


def frozen_from_fit(fit: dict[str, Any]) -> dict[str, Any]:
    """The fixed rule with the beta round 26 estimated for it on the fit years."""
    row = next(r for r in fit["grid"] if all(r[k] == v for k, v in RULE27.items()))
    return {**RULE27, "params": list(RULE27), "beta": row["beta"], "fit_t_nw": row["t_nw"],
            "fit_ann_return": row["ann_return"]}  # fmt: skip


def main(stage: str) -> None:
    OUT27.mkdir(parents=True, exist_ok=True)
    if stage == "freeze":
        fz = frozen_from_fit(json.loads((OUT26 / "delivery_rise_fit.json").read_text()))
        save(OUT27 / "frozen.json", fz)
        print(fz)
    elif stage == "test":
        rule = json.loads((OUT27 / "frozen.json").read_text())
        if {k: rule[k] for k in RULE27} != RULE27:
            raise SystemExit("frozen rule differs from the plan")
        c, ps, moves, ideas = setup26()
        res = r10.test10("delivery_rise", rule, c, ps, moves, ideas, ALPHA27)
        save(OUT27 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
