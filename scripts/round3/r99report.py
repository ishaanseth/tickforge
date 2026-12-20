"""Tables for round 99 (docs/round99_plan.md): python scripts/round3/r99report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r99 import N_TESTS99, OUT99

if __name__ == "__main__":
    print(futbook.report(99, OUT99, "186. Big moves with and without news", {"n": "Stocks a side"}, N_TESTS99,
                         ROOT / "README.md"))  # fmt: skip
