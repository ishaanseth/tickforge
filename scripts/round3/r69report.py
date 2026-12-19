"""Tables for round 69 (docs/round69_plan.md): python scripts/round3/r69report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r69 import N_TESTS69, OUT69

LABELS = {"seasonal": "137. Same-month seasonality", "long_reversal": "138. Long-term reversal"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(69, OUT69 / name, label, {"n": "Stocks a side"}, N_TESTS69, None,
                              "February 2013 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT69 / "report.md").write_text("# Round 69 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round69 -->\n{text}\n<!-- end:round69 -->"
    new = re.sub(r"<!-- begin:round69 -->.*?<!-- end:round69 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
