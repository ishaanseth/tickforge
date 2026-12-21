"""Tables for round 179 (docs/round179_plan.md): python scripts/round3/r179report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r179 import N_TESTS179, OUT179

if __name__ == "__main__":
    print(futbook.report(179, OUT179, "269. Daytime reversal", {"n": "Stocks a side"}, N_TESTS179,
                         ROOT / "README.md"))  # fmt: skip
