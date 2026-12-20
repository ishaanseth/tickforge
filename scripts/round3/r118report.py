"""Tables for round 118 (docs/round118_plan.md): python scripts/round3/r118report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r118 import N_TESTS118, OUT118

if __name__ == "__main__":
    print(futbook.report(118, OUT118, "205. Fading joint news coverage", {"n": "Stocks a side"}, N_TESTS118,
                         ROOT / "README.md"))  # fmt: skip
