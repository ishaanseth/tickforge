"""Tables for round 144 (docs/round144_plan.md): python scripts/round3/r144report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r144 import N_TESTS144, OUT144

if __name__ == "__main__":
    print(futbook.report(144, OUT144, "234. Tone of results news", {"n": "Stocks a side"}, N_TESTS144,
                         ROOT / "README.md"))  # fmt: skip
