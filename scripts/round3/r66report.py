"""Tables for round 66 (docs/round66_plan.md): python scripts/round3/r66report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r66 import N_TESTS66, OUT66

LABELS = {
    "momentum": "130. Momentum",
    "lottery": "131. Lottery stocks avoided",
    "near_high": "132. Near the 52-week high",
}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(66, OUT66 / name, label, {"n": "Stocks a side"}, N_TESTS66, None,
                              "February 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT66 / "report.md").write_text("# Round 66 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round66 -->\n{text}\n<!-- end:round66 -->"
    new = re.sub(r"<!-- begin:round66 -->.*?<!-- end:round66 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:3000])
