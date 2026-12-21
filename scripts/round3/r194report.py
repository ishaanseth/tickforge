"""Tables for round 194 (docs/round194_plan.md): python scripts/round3/r194report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r194 import N_TESTS194, OUT194

if __name__ == "__main__":
    print(futbook.report(194, OUT194, "284. Nominal price", {"n": "Stocks a side"}, N_TESTS194,
                         ROOT / "README.md"))  # fmt: skip
