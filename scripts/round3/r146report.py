"""Tables for round 146 (docs/round146_plan.md): python scripts/round3/r146report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r146 import N_TESTS146, OUT146

if __name__ == "__main__":
    print(futbook.report(146, OUT146, "236. Peer momentum", {"n": "Stocks a side"}, N_TESTS146,
                         ROOT / "README.md"))  # fmt: skip
