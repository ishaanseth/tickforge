"""Tables for round 87 (docs/round87_plan.md): python scripts/round3/r87report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r87 import N_TESTS87, OUT87

LABELS = {"rollover": "170. Signed rollover", "buildup": "171. Signed build-up"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(87, OUT87 / name, label, {"n": "Stocks a side"}, N_TESTS87, None,
                              "March 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT87 / "report.md").write_text("# Round 87 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round87 -->\n{text}\n<!-- end:round87 -->"
    new = re.sub(r"<!-- begin:round87 -->.*?<!-- end:round87 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
