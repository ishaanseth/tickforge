"""Tables for round 157 (docs/round157_plan.md): python scripts/round3/r157report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r157 import N_TESTS157, OUT157

if __name__ == "__main__":
    print(futbook.report(157, OUT157, "247. Late-day price pressure", {"n": "Stocks a side"}, N_TESTS157,
                         ROOT / "README.md"))  # fmt: skip
