"""Tables for round 185 (docs/round185_plan.md): python scripts/round3/r185report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r185 import ALPHA185, OUT185

if __name__ == "__main__":
    dc = json.loads((OUT185 / "data_check.json").read_text())
    body = (
        "| Fit months | Median purchases a month | Fewest | Months with 10 or more | Needed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['fit_months']} | {dc['median_purchases']:.1f} | {dc['min_purchases']} | "
        f"{100 * dc['share_10_or_more']:.1f}% | 90% |\n\n"
        "Data check on the fit months (January 2010 to December 2020), with 5-day holding: purchases after a locked "
        "upper-limit close among shares trading at least Rs 50 lakh a day. Too many months had fewer than 10, so "
        f"nothing was fitted or tested; the bar would have been p below {ALPHA185:.6f}."
    )
    (OUT185 / "report.md").write_text(f"# Round 185 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round185 -->.*?<!-- end:round185 -->",
                             lambda _: f"<!-- begin:round185 -->\n{body}\n<!-- end:round185 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
