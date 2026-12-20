"""Tables for round 142 (docs/round142_plan.md): python scripts/round3/r142report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r142 import N_TESTS142, OUT142

if __name__ == "__main__":
    print(futbook.report(142, OUT142, "232. Option-active futures, week after expiry", {"n": "Stocks a side"}, N_TESTS142,
                         ROOT / "README.md"))  # fmt: skip
