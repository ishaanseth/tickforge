"""Tables for round 108 (docs/round108_plan.md): python scripts/round3/r108report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r108 import N_TESTS108, OUT108

if __name__ == "__main__":
    print(futbook.report(108, OUT108, "195. Dividend growth", {"n": "Stocks a side"}, N_TESTS108,
                         ROOT / "README.md"))  # fmt: skip
