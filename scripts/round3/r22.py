"""Round 22: the moon study's own rule, tested once (docs/round22_plan.md), idea 86.

Round 21's moon age on round 5's machine: long Nifty futures within 7 days of a new moon, short within 7 days of
a full moon. One fixed rule, with the beta round 21 estimated for it on 2007 to 2016.

Usage: python r22.py freeze | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

from r3common import ROOT, Point, save
from r5common import build, test_idea
from r21 import IDEA21, OUT21

OUT22 = ROOT / "results" / "round22"
N_TESTS22 = 86  # 85 tests in rounds 1 to 21 and the fund test, 1 rule here
ALPHA22 = 0.05 / N_TESTS22
RULE22: Point = {"k": 7, "mode": "long_short"}


def passes22(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA22)


def frozen_from_fit(fit: dict[str, Any]) -> dict[str, Any]:
    """The fixed rule with the beta round 21 estimated for it on the fit years."""
    row = next(r for r in fit["grid"] if all(r[k] == v for k, v in RULE22.items()))
    return {**RULE22, "params": list(RULE22), "beta": row["beta"]}


def main(stage: str) -> None:
    OUT22.mkdir(parents=True, exist_ok=True)
    if stage == "freeze":
        fz = frozen_from_fit(json.loads((OUT21 / "moon_fit.json").read_text()))
        save(OUT22 / "frozen.json", fz)
        print(fz)
    elif stage == "test":
        rule = json.loads((OUT22 / "frozen.json").read_text())
        if {k: rule[k] for k in RULE22} != RULE22:
            raise SystemExit("frozen rule differs from the plan")
        out = test_idea("moon_paper", IDEA21, rule, build("nifty"))
        out["bar"], out["passes"] = ALPHA22, passes22(out)
        save(OUT22 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(out["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
