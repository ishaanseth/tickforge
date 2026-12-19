"""Tables for round 89 (docs/round89_plan.md): python scripts/round3/r89report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r89 import N_TESTS89, OUT89

if __name__ == "__main__":
    print(futbook.report(89, OUT89, "173. Last fortnight's winners", {"n": "Stocks a side"}, N_TESTS89,
                         ROOT / "README.md", "February 2010 to December 2020"))  # fmt: skip
