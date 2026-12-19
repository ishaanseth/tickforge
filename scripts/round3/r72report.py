"""Tables for round 72 (docs/round72_plan.md): python scripts/round3/r72report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r72 import N_TESTS72, OUT72

LABELS = {"downside_beta": "143. Downside beta", "coskew": "144. Negative coskewness"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(72, OUT72 / name, label, {"n": "Stocks a side"}, N_TESTS72, None,
                              "February 2011 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT72 / "report.md").write_text("# Round 72 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round72 -->\n{text}\n<!-- end:round72 -->"
    new = re.sub(r"<!-- begin:round72 -->.*?<!-- end:round72 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
