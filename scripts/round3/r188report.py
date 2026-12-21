"""Tables for round 188 (docs/round188_plan.md): python scripts/round3/r188report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r188 import N_TESTS188, OUT188

if __name__ == "__main__":
    print(futbook.report(188, OUT188, "278. A learned map from daily returns", {"n": "Stocks a side"}, N_TESTS188,
                         ROOT / "README.md"))  # fmt: skip
