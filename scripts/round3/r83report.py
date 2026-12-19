"""Tables for round 83 (docs/round83_plan.md): python scripts/round3/r83report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r83 import ALPHA83, OUT83

if __name__ == "__main__":
    dc = json.loads((OUT83 / "data_check.json").read_text())
    rows = ["| Window | Fit periods | Median new entrants | Periods with 3 or more | Enough? |",
            "|---|---:|---:|---:|:---:|"]  # fmt: skip
    for w in (3, 6):
        v = dc[f"W{w}"]
        rows.append(f"| {w} months | {v['periods']} | {v['median_entrants']:.0f} | {v['share_with_3'] * 100:.0f}% | "
                    f"{'yes' if v['ok'] else 'no'} |")  # fmt: skip
    body = "\n".join(rows) + (
        f"\n\nData check on the fit periods, July 2010 to December 2020: {dc['entrants']} symbols got their first "
        "stock future from March 2010 on. The plan needed 3 or more entrants in at least 90% of periods for the "
        f"6-month window, so nothing was fitted or tested; the bar would have been p below {ALPHA83:.6f}."
    )
    (OUT83 / "report.md").write_text(f"# Round 83 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(r"<!-- begin:round83 -->.*?<!-- end:round83 -->",
                 lambda _: f"<!-- begin:round83 -->\n{body}\n<!-- end:round83 -->", text, flags=re.DOTALL)  # fmt: skip
    if new != text:
        readme.write_text(new)
    print(body)
