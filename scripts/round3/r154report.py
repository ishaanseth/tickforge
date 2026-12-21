"""Tables for round 154 (docs/round154_plan.md): python scripts/round3/r154report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r154 import N_TESTS154, OUT154

if __name__ == "__main__":
    print(futbook.report(154, OUT154, "244. The busy month a year ago", {"n": "Stocks a side"}, N_TESTS154,
                         ROOT / "README.md"))  # fmt: skip
