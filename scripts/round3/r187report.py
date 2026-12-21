"""Tables for round 187 (docs/round187_plan.md): python scripts/round3/r187report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r187 import ALPHA187, OUT187

if __name__ == "__main__":
    dc = json.loads((OUT187 / "data_check.json").read_text())
    body = (
        "| Fit months | Median purchases a month | Fewest | Months with 5 or more | Needed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['fit_months']} | {dc['median_purchases']:.1f} | {dc['min_purchases']} | "
        f"{100 * dc['share_5_or_more']:.1f}% | 90% |\n\n"
        "Data check on the fit months (January 2010 to December 2020), with 5-day holding: purchases after a locked "
        "lower-limit close among shares trading at least Rs 50 lakh a day. Too many months had fewer than 5, so "
        f"nothing was fitted or tested; the bar would have been p below {ALPHA187:.6f}."
    )
    (OUT187 / "report.md").write_text(f"# Round 187 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round187 -->.*?<!-- end:round187 -->",
                             lambda _: f"<!-- begin:round187 -->\n{body}\n<!-- end:round187 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
