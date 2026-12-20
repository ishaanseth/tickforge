"""Tables for round 131 (docs/round131_plan.md): python scripts/round3/r131report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r131 import N_TESTS131, OUT131

if __name__ == "__main__":
    print(futbook.report(131, OUT131, "221. Overnight tug of war", {"n": "Stocks a side"}, N_TESTS131,
                         ROOT / "README.md"))  # fmt: skip
