"""Tables for round 170 (docs/round170_plan.md): python scripts/round3/r170report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r170 import N_TESTS170, OUT170

if __name__ == "__main__":
    print(futbook.report(170, OUT170, "260. Four weak signals combined", {"n": "Stocks a side"}, N_TESTS170,
                         ROOT / "README.md"))  # fmt: skip
