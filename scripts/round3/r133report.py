"""Tables for round 133 (docs/round133_plan.md): python scripts/round3/r133report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r133 import N_TESTS133, OUT133

if __name__ == "__main__":
    print(futbook.report(133, OUT133, "223. Trend factor", {"n": "Stocks a side"}, N_TESTS133,
                         ROOT / "README.md"))  # fmt: skip
