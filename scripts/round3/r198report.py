"""Tables for round 198 (docs/round198_plan.md): python scripts/round3/r198report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r198 import ALPHA198, OUT198

if __name__ == "__main__":
    dc = json.loads((OUT198 / "data_check.json").read_text())
    body = (
        "| Fit months | Months with a reading | Needed |\n"
        "|---:|---:|---:|\n"
        f"| {dc['fit_months']} | {100 * dc['share_with_reading']:.1f}% | 90% |\n\n"
        "Data check on the fit months (January 2010 to December 2020). A month counts only with at least 10,000 "
        "share-days of Rs 50 lakh or more traded, and a reading needs 20 such months among the 24 before it; too "
        "many months fell short, all of them in 2011 to 2014, so nothing was fitted or tested; the bar would have "
        f"been p below {ALPHA198:.6f}."
    )
    (OUT198 / "report.md").write_text(f"# Round 198 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round198 -->.*?<!-- end:round198 -->",
                             lambda _: f"<!-- begin:round198 -->\n{body}\n<!-- end:round198 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
