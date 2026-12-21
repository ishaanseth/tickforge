"""Tables for round 192 (docs/round192_plan.md): python scripts/round3/r192report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r192 import N_TESTS192, OUT192

if __name__ == "__main__":
    print(futbook.report(192, OUT192, "282. Long-term winners", {"n": "Stocks a side"}, N_TESTS192,
                         ROOT / "README.md"))  # fmt: skip
