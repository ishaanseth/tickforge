"""Tables for round 101 (docs/round101_plan.md): python scripts/round3/r101report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r101 import N_TESTS101, OUT101

if __name__ == "__main__":
    print(futbook.report(101, OUT101, "188. Business-group spillovers", {"n": "Stocks a side"}, N_TESTS101,
                         ROOT / "README.md"))  # fmt: skip
