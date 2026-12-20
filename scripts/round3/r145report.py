"""Tables for round 145 (docs/round145_plan.md): python scripts/round3/r145report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r145 import ALPHA145, OUT145

if __name__ == "__main__":
    dc = json.loads((OUT145 / "data_check.json").read_text())
    body = (
        "| Fit periods | Median stocks scored | Fewest | Periods with fewer than 40 | Allowed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['fit_periods']} | {dc['stocks_median']:.0f} | {dc['stocks_min']} | {dc['periods_below_4n']} | 5 |\n\n"
        "Data check on the fit periods (expiries July 2016 to December 2020). A stock is scored only within 60 days "
        "of a results date that GDELT's results news reveals, so periods between results seasons had too few scored "
        f"stocks, and nothing was fitted or tested; the bar would have been p below {ALPHA145:.6f}."
    )
    (OUT145 / "report.md").write_text(f"# Round 145 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round145 -->.*?<!-- end:round145 -->",
                             lambda _: f"<!-- begin:round145 -->\n{body}\n<!-- end:round145 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
