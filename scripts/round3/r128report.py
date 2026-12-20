"""Tables for round 128 (docs/round128_plan.md): python scripts/round3/r128report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r128 import ALPHA128, OUT128

if __name__ == "__main__":
    dc = json.loads((OUT128 / "data_check.json").read_text())
    rows = ["| Window | Median upgraded | Median downgraded | Fit periods with 3 or more on each side | Enough? |",
            "|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for w in (30, 60):
        v = dc[f"W{w}"]
        rows.append(f"| {w} days | {v['median_up']:.1f} | {v['median_down']:.1f} | {v['share_with_3_each']:.0%} | "
                    f"{'yes' if v['ok'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nData check on the 54 fit periods (expiries July 2016 to December 2020). The plan "
            "needed 3 or more shares on each side in at least 90% of periods for the 60-day window, so nothing was "
            f"fitted or tested; the bar would have been p below {ALPHA128:.6f}.")  # fmt: skip
    (OUT128 / "report.md").write_text(f"# Round 128 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round128 -->.*?<!-- end:round128 -->",
                             lambda _: f"<!-- begin:round128 -->\n{body}\n<!-- end:round128 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
