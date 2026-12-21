"""Tables for round 150 (docs/round150_plan.md): python scripts/round3/r150report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r150 import N_TESTS150, OUT150

if __name__ == "__main__":
    print(futbook.report(150, OUT150, "240. Sensitivity to India VIX", {"n": "Stocks a side", "w": "Days"}, N_TESTS150,
                         ROOT / "README.md"))  # fmt: skip
