"""Tables for round 82 (docs/round82_plan.md): python scripts/round3/r82report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r82 import N_TESTS82, OUT82

LABELS = {"delay": "162. Price delay", "steady": "163. Steady trading"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(82, OUT82 / name, label, {"n": "Stocks a side"}, N_TESTS82, None,
                              "February 2011 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT82 / "report.md").write_text("# Round 82 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round82 -->\n{text}\n<!-- end:round82 -->"
    new = re.sub(r"<!-- begin:round82 -->.*?<!-- end:round82 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
