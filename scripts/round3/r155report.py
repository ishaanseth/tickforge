"""Tables for round 155 (docs/round155_plan.md): python scripts/round3/r155report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r155 import N_TESTS155, OUT155

if __name__ == "__main__":
    print(futbook.report(155, OUT155, "245. Liquidity risk", {"n": "Stocks a side"}, N_TESTS155,
                         ROOT / "README.md"))  # fmt: skip
