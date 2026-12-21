"""Tables for round 174 (docs/round174_plan.md): python scripts/round3/r174report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r174 import N_TESTS174, OUT174

if __name__ == "__main__":
    print(futbook.report(174, OUT174, "264. Reversal within industries", {"n": "Stocks a side"}, N_TESTS174,
                         ROOT / "README.md"))  # fmt: skip
