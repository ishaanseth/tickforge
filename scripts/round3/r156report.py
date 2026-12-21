"""Tables for round 156 (docs/round156_plan.md): python scripts/round3/r156report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r156 import N_TESTS156, OUT156

if __name__ == "__main__":
    print(futbook.report(156, OUT156, "246. Liquidity hold-up", {"n": "Stocks a side"}, N_TESTS156,
                         ROOT / "README.md"))  # fmt: skip
