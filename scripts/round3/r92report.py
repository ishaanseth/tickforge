"""Tables for round 92 (docs/round92_plan.md): python scripts/round3/r92report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r92 import N_TESTS92, OUT92

if __name__ == "__main__":
    print(futbook.report(92, OUT92, "176. Light open interest", {"n": "Stocks a side"}, N_TESTS92,
                         ROOT / "README.md", "February 2010 to December 2020"))  # fmt: skip
