"""Tables for round 111 (docs/round111_plan.md): python scripts/round3/r111report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r111 import N_TESTS111, OUT111

if __name__ == "__main__":
    print(futbook.report(111, OUT111, "198. Regulator and investigator news", {"n": "Stocks a side"}, N_TESTS111,
                         ROOT / "README.md"))  # fmt: skip
