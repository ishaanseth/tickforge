"""Tables for round 168 (docs/round168_plan.md): python scripts/round3/r168report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r168 import N_TESTS168, OUT168

if __name__ == "__main__":
    print(futbook.report(168, OUT168, "258. Return kurtosis", {"n": "Stocks a side"}, N_TESTS168,
                         ROOT / "README.md"))  # fmt: skip
