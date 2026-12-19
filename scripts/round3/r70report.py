"""Tables for round 70 (docs/round70_plan.md): python scripts/round3/r70report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r70 import N_TESTS70, OUT70

LABELS = {"volume_shock": "139. Futures volume shock", "oi_growth": "140. Open-interest growth"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(70, OUT70 / name, label, {"n": "Stocks a side"}, N_TESTS70, None,
                              "February 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT70 / "report.md").write_text("# Round 70 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round70 -->\n{text}\n<!-- end:round70 -->"
    new = re.sub(r"<!-- begin:round70 -->.*?<!-- end:round70 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
