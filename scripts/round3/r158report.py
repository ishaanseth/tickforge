"""Tables for round 158 (docs/round158_plan.md): python scripts/round3/r158report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r158 import N_TESTS158, OUT158

if __name__ == "__main__":
    print(futbook.report(158, OUT158, "248. The trend in trading activity", {"n": "Stocks a side"}, N_TESTS158,
                         ROOT / "README.md"))  # fmt: skip
