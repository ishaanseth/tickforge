"""Tables for round 75 (docs/round75_plan.md): python scripts/round3/r75report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r75 import N_TESTS75, OUT75

LABELS = {"low_churn": "148. Low futures churn (units wrong, see text)", "news_drift": "149. News-day drift"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(75, OUT75 / name, label, {"n": "Stocks a side"}, N_TESTS75, None,
                              "February 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT75 / "report.md").write_text("# Round 75 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round75 -->\n{text}\n<!-- end:round75 -->"
    new = re.sub(r"<!-- begin:round75 -->.*?<!-- end:round75 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
