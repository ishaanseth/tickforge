"""Tables for round 74 (docs/round74_plan.md): python scripts/round3/r74report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r74 import N_TESTS74, OUT74

LABELS = {"acceleration": "146. Price acceleration", "low_skew": "147. Low return skewness"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(74, OUT74 / name, label, {"n": "Stocks a side"}, N_TESTS74, None,
                              "February 2011 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT74 / "report.md").write_text("# Round 74 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round74 -->\n{text}\n<!-- end:round74 -->"
    new = re.sub(r"<!-- begin:round74 -->.*?<!-- end:round74 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
