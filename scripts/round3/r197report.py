"""Tables for round 197 (docs/round197_plan.md): python scripts/round3/r197report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r197 import N_TESTS197, OUT197

if __name__ == "__main__":
    label = "287. Long-term winners against their industry"
    print(futbook.report(197, OUT197, label, {"n": "Stocks a side"}, N_TESTS197, ROOT / "README.md"))
