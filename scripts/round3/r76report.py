"""Tables for round 76 (docs/round76_plan.md): python scripts/round3/r76report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r76 import N_TESTS76, OUT76

if __name__ == "__main__":
    print(futbook.report(76, OUT76, "150. Dear against cheap", {"n": "Stocks a side"}, N_TESTS76, ROOT / "README.md",
                         "February 2010 to December 2020"))  # fmt: skip
