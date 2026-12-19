"""Tables for round 88 (docs/round88_plan.md): python scripts/round3/r88report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r88 import N_TESTS88, OUT88

if __name__ == "__main__":
    body = futbook.report(88, OUT88, "172. Learned combination", {"model": "Model", "n": "Stocks a side"}, N_TESTS88,
                          None, "February 2014 to December 2020")  # fmt: skip
    body = body.replace("| 172. Learned combination | ridge |", "| 172. Learned combination | ridge regression |")
    body = body.replace("| 172. Learned combination | trees |", "| 172. Learned combination | boosted trees |")
    (OUT88 / "report.md").write_text(f"# Round 88 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(r"<!-- begin:round88 -->.*?<!-- end:round88 -->",
                 lambda _: f"<!-- begin:round88 -->\n{body}\n<!-- end:round88 -->", text, flags=re.DOTALL)  # fmt: skip
    if new != text:
        readme.write_text(new)
    print(body)
