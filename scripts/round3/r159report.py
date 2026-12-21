"""Tables for round 159 (docs/round159_plan.md): python scripts/round3/r159report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r159 import N_TESTS159, OUT159

if __name__ == "__main__":
    print(futbook.report(159, OUT159, "249. Slow reaction to the rupee", {"n": "Stocks a side"}, N_TESTS159,
                         ROOT / "README.md"))  # fmt: skip
