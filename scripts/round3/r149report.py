"""Tables for round 149 (docs/round149_plan.md): python scripts/round3/r149report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r149 import N_TESTS149, OUT149

if __name__ == "__main__":
    print(futbook.report(149, OUT149, "239. Closes below the midpoint", {"n": "Stocks a side"}, N_TESTS149,
                         ROOT / "README.md"))  # fmt: skip
