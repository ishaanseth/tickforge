"""Tables for round 81 (docs/round81_plan.md): python scripts/round3/r81report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r81 import N_TESTS81, OUT81

LABELS = {"option_share": "160. Option to share trading", "put_call": "161. Put to call trading"}

if __name__ == "__main__":
    readme = ROOT / "README.md"
    parts = []
    for name, label in LABELS.items():
        body = futbook.report(81, OUT81 / name, label, {"n": "Stocks a side"}, N_TESTS81, None,
                              "February 2010 to December 2020")  # fmt: skip
        parts.append(f"**{label}**\n\n{body}")
    text = "\n\n".join(parts)
    (OUT81 / "report.md").write_text("# Round 81 results\n\n" + text + "\n")
    old = readme.read_text()
    block = f"<!-- begin:round81 -->\n{text}\n<!-- end:round81 -->"
    new = re.sub(r"<!-- begin:round81 -->.*?<!-- end:round81 -->", lambda _: block, old, flags=re.DOTALL)
    if new != old:
        readme.write_text(new)
    print(text[:2000])
