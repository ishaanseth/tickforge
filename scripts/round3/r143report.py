"""Tables for round 143 (docs/round143_plan.md): python scripts/round3/r143report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r143 import N_TESTS143, OUT143

if __name__ == "__main__":
    label = "233. Option-quiet against option-active, all month"
    print(futbook.report(143, OUT143, label, {"n": "Stocks a side"}, N_TESTS143, ROOT / "README.md"))
