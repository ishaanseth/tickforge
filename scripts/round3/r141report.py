"""Tables for round 141 (docs/round141_plan.md): python scripts/round3/r141report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r141 import N_TESTS141, OUT141

if __name__ == "__main__":
    print(futbook.report(141, OUT141, "231. Option-quiet futures, expiry week", {"n": "Stocks a side"}, N_TESTS141,
                         ROOT / "README.md"))  # fmt: skip
