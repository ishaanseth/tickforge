"""Tables for round 135 (docs/round135_plan.md): python scripts/round3/r135report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r135 import ALPHA135, OUT135

if __name__ == "__main__":
    dc = json.loads((OUT135 / "data_check.json").read_text())
    body = (
        "| Fit days | Days with a Nifty tracker | Fit months | Months with a position | Needed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['fit_days']} | {dc['share_days_with_tracker']:.1%} | {dc['fit_months']} | "
        f"{dc['share_months_with_position']:.1%} | 90% and 90% |\n\n"
        "Data check on January 2010 to December 2020. Securities ever found to track the Nifty: "
        f"{', '.join(dc['symbols_ever'])}. The plan's test (a 60-day correlation with the Nifty of at least 0.99, a "
        "slope of 0.95 to 1.05 and Rs 50 lakh a day traded) was met on too few days, so nothing was fitted or tested; "
        f"the bar would have been p below {ALPHA135:.6f}."
    )
    (OUT135 / "report.md").write_text(f"# Round 135 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round135 -->.*?<!-- end:round135 -->",
                             lambda _: f"<!-- begin:round135 -->\n{body}\n<!-- end:round135 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
