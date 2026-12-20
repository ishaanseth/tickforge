"""Tables for round 107 (docs/round107_plan.md): python scripts/round3/r107report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r107 import N_TESTS107, OUT107

if __name__ == "__main__":
    print(futbook.report(107, OUT107, "194. Volatility of volatility", {"n": "Stocks a side"}, N_TESTS107,
                         ROOT / "README.md"))  # fmt: skip
