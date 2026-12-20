"""Tables for round 134 (docs/round134_plan.md): python scripts/round3/r134report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r134 import ALPHA134, OUT134

if __name__ == "__main__":
    dc = json.loads((OUT134 / "data_check.json").read_text())
    body = (
        "| Fit periods | Median drifting shares scored | Fewest | Periods with fewer than 20 | Allowed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['fit_periods']} | {dc['stocks_median']:.1f} | {dc['stocks_min']} | {dc['periods_below_4n']} | 5 |\n\n"
        "Data check on the fit periods (expiries July 2016 to December 2020). Few stock-futures shares rise on more "
        "than 60% of 63 days, so the plan's minimum of 20 scored shares was missed in most periods and nothing was "
        f"fitted or tested; the bar would have been p below {ALPHA134:.6f}."
    )
    (OUT134 / "report.md").write_text(f"# Round 134 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round134 -->.*?<!-- end:round134 -->",
                             lambda _: f"<!-- begin:round134 -->\n{body}\n<!-- end:round134 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
