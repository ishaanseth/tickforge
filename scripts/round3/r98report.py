"""Tables for round 98 (docs/round98_plan.md): python scripts/round3/r98report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r98 import N_TESTS98, OUT98

if __name__ == "__main__":
    print(futbook.report(98, OUT98, "185. Fading retail enthusiasm", {"n": "Stocks a side"}, N_TESTS98,
                         ROOT / "README.md"))  # fmt: skip
