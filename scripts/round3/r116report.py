"""Tables for round 116 (docs/round116_plan.md): python scripts/round3/r116report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r116 import N_TESTS116, OUT116

if __name__ == "__main__":
    print(futbook.report(116, OUT116, "203. Physical momentum", {"n": "Stocks a side"}, N_TESTS116,
                         ROOT / "README.md"))  # fmt: skip
