"""Tables for round 104 (docs/round104_plan.md): python scripts/round3/r104report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r104 import N_TESTS104, OUT104

if __name__ == "__main__":
    print(futbook.report(104, OUT104, "191. Shares linked in the news", {"n": "Stocks a side"}, N_TESTS104,
                         ROOT / "README.md"))  # fmt: skip
