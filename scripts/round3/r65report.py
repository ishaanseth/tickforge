"""Tables for round 65 (docs/round65_plan.md): python scripts/round3/r65report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r65 import N_TESTS65, OUT65

if __name__ == "__main__":
    print(futbook.report(65, OUT65, "129. Low idiosyncratic volatility", {"days": "Days", "n": "Stocks a side"},
                         N_TESTS65, ROOT / "README.md"))  # fmt: skip
