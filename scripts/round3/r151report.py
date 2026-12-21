"""Tables for round 151 (docs/round151_plan.md): python scripts/round3/r151report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r151 import N_TESTS151, OUT151

if __name__ == "__main__":
    print(futbook.report(151, OUT151, "241. Salience theory", {"n": "Stocks a side"}, N_TESTS151,
                         ROOT / "README.md"))  # fmt: skip
