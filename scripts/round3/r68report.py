"""Tables for round 68 (docs/round68_plan.md): python scripts/round3/r68report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r68 import N_TESTS68, OUT68

LABELS = {"pcr": "135. Low put-call ratio", "frog": "136. Frog in the pan"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(68, OUT68 / name, label, {"n": "Stocks a side"}, N_TESTS68, None,
                              "February 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT68 / "report.md").write_text("# Round 68 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round68 -->\n{text}\n<!-- end:round68 -->"
    new = re.sub(r"<!-- begin:round68 -->.*?<!-- end:round68 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
