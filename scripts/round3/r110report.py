"""Tables for round 110 (docs/round110_plan.md): python scripts/round3/r110report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r110 import N_TESTS110, OUT110

if __name__ == "__main__":
    print(futbook.report(110, OUT110, "197. Credit-rating news", {"n": "Stocks a side"}, N_TESTS110,
                         ROOT / "README.md"))  # fmt: skip
