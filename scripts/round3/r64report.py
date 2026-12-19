"""Tables for round 64 (docs/round64_plan.md): python scripts/round3/r64report.py"""

from __future__ import annotations

import futbook
from r3common import ROOT
from r64 import N_TESTS64, OUT64

if __name__ == "__main__":
    print(futbook.report(64, OUT64, "128. Realised less implied volatility", {"days": "Days", "n": "Stocks a side"},
                         N_TESTS64, ROOT / "README.md"))  # fmt: skip
