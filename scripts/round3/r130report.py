"""Tables for round 130 (docs/round130_plan.md): python scripts/round3/r130report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r130 import ALPHA130, OUT130

if __name__ == "__main__":
    dc = json.loads((OUT130 / "data_check.json").read_text())
    rows = ["| Window | Median shares flagged | Fit periods with 3 or more | Enough? |", "|---:|---:|---:|:---:|"]
    for w in (30, 60):
        v = dc[f"W{w}"]
        rows.append(f"| {w} days | {v['median_names']:.1f} | {v['share_with_3']:.0%} | {'yes' if v['ok'] else 'no'} |")
    body = ("\n".join(rows) + "\n\nData check on the 54 fit periods (expiries July 2016 to December 2020). The plan "
            "needed 3 or more shares in at least 90% of periods for the 60-day window, so nothing was fitted or "
            f"tested; the bar would have been p below {ALPHA130:.6f}.")  # fmt: skip
    (OUT130 / "report.md").write_text(f"# Round 130 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round130 -->.*?<!-- end:round130 -->",
                             lambda _: f"<!-- begin:round130 -->\n{body}\n<!-- end:round130 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
