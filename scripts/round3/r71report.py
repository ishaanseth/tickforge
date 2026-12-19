"""Tables for round 71 (docs/round71_plan.md): python scripts/round3/r71report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r71 import N_TESTS71, OUT71

LABELS = {"resid_momentum": "141. Residual momentum", "intermediate": "142. Intermediate momentum"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(71, OUT71 / name, label, {"n": "Stocks a side"}, N_TESTS71, None,
                              "February 2011 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT71 / "report.md").write_text("# Round 71 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round71 -->\n{text}\n<!-- end:round71 -->"
    new = re.sub(r"<!-- begin:round71 -->.*?<!-- end:round71 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
