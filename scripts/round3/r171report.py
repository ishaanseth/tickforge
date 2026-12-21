"""Tables for round 171 (docs/round171_plan.md): python scripts/round3/r171report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r171 import N_TESTS171, OUT171

if __name__ == "__main__":
    print(futbook.report(171, OUT171, "261. Combined signals, against beta", {"n": "Stocks a side"}, N_TESTS171,
                         ROOT / "README.md"))  # fmt: skip
