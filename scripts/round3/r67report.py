"""Tables for round 67 (docs/round67_plan.md): python scripts/round3/r67report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r67 import N_TESTS67, OUT67

LABELS = {"skew": "133. Steep put skew avoided", "carry": "134. Futures carry"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(67, OUT67 / name, label, {"n": "Stocks a side"}, N_TESTS67, None,
                              "February 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT67 / "report.md").write_text("# Round 67 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round67 -->\n{text}\n<!-- end:round67 -->"
    new = re.sub(r"<!-- begin:round67 -->.*?<!-- end:round67 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
