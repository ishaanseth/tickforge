"""Tables for round 136 (docs/round136_plan.md): python scripts/round3/r136report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r136 import N_TESTS136, OUT136

if __name__ == "__main__":
    print(futbook.report(136, OUT136, "226. Call against put open-interest growth", {"n": "Stocks a side"}, N_TESTS136,
                         ROOT / "README.md"))  # fmt: skip
