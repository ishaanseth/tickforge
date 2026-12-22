"""Tables for round 241 (docs/round241_plan.md): python scripts/round3/r241report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r241 import ALPHA241, OUT241

if __name__ == "__main__":
    dc = json.loads((OUT241 / "data_check.json").read_text())
    rows = ["| Window | Fit periods | Median shares flagged | Periods with 3 or more | Needed |",
            "|---:|---:|---:|---:|---:|"]  # fmt: skip
    for w in (60, 120):
        v = dc[f"W{w}"]
        rows.append(f"| {w} days | {v['periods']} | {v['median_names']:.0f} | {100 * v['share_with_3']:.1f}% | 90% |")
    body = ("\n".join(rows) + "\n\nData check on expiries July 2016 to December 2020. Too few F&O companies had news "
            "of a dividend increase in most months, so nothing was fitted or tested; the bar would have been p below "
            f"{ALPHA241:.6f}.")  # fmt: skip
    (OUT241 / "report.md").write_text(f"# Round 241 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round241 -->.*?<!-- end:round241 -->",
                             lambda _: f"<!-- begin:round241 -->\n{body}\n<!-- end:round241 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
