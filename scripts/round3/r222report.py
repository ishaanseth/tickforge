"""Tables for round 222 (docs/round222_plan.md): python scripts/round3/r222report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r222 import N_TESTS222, OUT222

if __name__ == "__main__":
    print(futbook.report(222, OUT222, "312. Prospect theory value", {"n": "Stocks a side"}, N_TESTS222,
                         ROOT / "README.md"))  # fmt: skip
