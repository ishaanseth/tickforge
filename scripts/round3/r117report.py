"""Tables for round 117 (docs/round117_plan.md): python scripts/round3/r117report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r117 import N_TESTS117, OUT117

if __name__ == "__main__":
    print(futbook.report(117, OUT117, "204. News network degree", {"n": "Stocks a side"}, N_TESTS117,
                         ROOT / "README.md"))  # fmt: skip
