"""Tables for round 103 (docs/round103_plan.md): python scripts/round3/r103report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r103 import N_TESTS103, OUT103

if __name__ == "__main__":
    print(futbook.report(103, OUT103, "190. High dividend yield", {"n": "Stocks a side"}, N_TESTS103,
                         ROOT / "README.md"))  # fmt: skip
