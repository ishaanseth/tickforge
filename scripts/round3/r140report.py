"""Tables for round 140 (docs/round140_plan.md): python scripts/round3/r140report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r140 import N_TESTS140, OUT140

if __name__ == "__main__":
    print(futbook.report(140, OUT140, "230. Option-active futures, expiry week", {"n": "Stocks a side"}, N_TESTS140,
                         ROOT / "README.md"))  # fmt: skip
