"""Tables for round 148 (docs/round148_plan.md): python scripts/round3/r148report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r148 import N_TESTS148, OUT148

if __name__ == "__main__":
    print(futbook.report(148, OUT148, "238. Continuing overreaction", {"n": "Stocks a side"}, N_TESTS148,
                         ROOT / "README.md"))  # fmt: skip
