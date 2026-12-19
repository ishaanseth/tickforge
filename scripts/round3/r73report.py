"""Tables for round 73 (docs/round73_plan.md): python scripts/round3/r73report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r73 import N_TESTS73, OUT73

if __name__ == "__main__":
    print(futbook.report(73, OUT73, "145. Basis momentum", {"n": "Stocks a side"}, N_TESTS73, ROOT / "README.md",
                         "February 2011 to December 2020"))  # fmt: skip
