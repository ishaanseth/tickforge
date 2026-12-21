"""Tables for round 172 (docs/round172_plan.md): python scripts/round3/r172report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r172 import N_TESTS172, OUT172

if __name__ == "__main__":
    print(futbook.report(172, OUT172, "262. Momentum against beta", {"n": "Stocks a side"}, N_TESTS172,
                         ROOT / "README.md"))  # fmt: skip
