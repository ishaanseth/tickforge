"""Tables for round 112 (docs/round112_plan.md): python scripts/round3/r112report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r112 import N_TESTS112, OUT112

if __name__ == "__main__":
    print(futbook.report(112, OUT112, "199. Speculative call buying", {"n": "Stocks a side"}, N_TESTS112,
                         ROOT / "README.md"))  # fmt: skip
