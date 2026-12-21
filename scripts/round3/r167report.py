"""Tables for round 167 (docs/round167_plan.md): python scripts/round3/r167report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r167 import N_TESTS167, OUT167

if __name__ == "__main__":
    label = "257. Closes above the midpoint, against beta"
    print(futbook.report(167, OUT167, label, {"n": "Stocks a side"}, N_TESTS167, ROOT / "README.md"))
