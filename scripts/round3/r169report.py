"""Tables for round 169 (docs/round169_plan.md): python scripts/round3/r169report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r169 import N_TESTS169, OUT169

if __name__ == "__main__":
    print(futbook.report(169, OUT169, "259. Call-put information ratio", {"n": "Stocks a side"}, N_TESTS169,
                         ROOT / "README.md"))  # fmt: skip
