"""Tables for round 132 (docs/round132_plan.md): python scripts/round3/r132report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r132 import N_TESTS132, OUT132

if __name__ == "__main__":
    print(futbook.report(132, OUT132, "222. Average trade size rose", {"n": "Stocks a side"}, N_TESTS132,
                         ROOT / "README.md"))  # fmt: skip
