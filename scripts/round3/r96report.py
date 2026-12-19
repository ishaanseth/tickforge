"""Tables for round 96 (docs/round96_plan.md): python scripts/round3/r96report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r96 import N_TESTS96, OUT96

if __name__ == "__main__":
    shock = futbook.report(96, OUT96 / "shock", "181. Attention shock", {"side": "Buy", "n": "Stocks a side"},
                           N_TESTS96, None)  # fmt: skip
    neglect = futbook.report(96, OUT96 / "neglect", "182. Neglected shares", {"n": "Stocks a side"}, N_TESTS96, None)
    body = shock.split("\n\nFit years:")[0] + "\n\n" + neglect
    (OUT96 / "report.md").write_text(f"# Round 96 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round96 -->\n{body}\n<!-- end:round96 -->"
    readme.write_text(re.sub(r"<!-- begin:round96 -->.*?<!-- end:round96 -->", lambda _: block, text, flags=re.DOTALL))
    print(body)
