"""Tables for round 126 (docs/round126_plan.md): python scripts/round3/r126report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r126 import ALPHA126, OUT126

if __name__ == "__main__":
    dc = json.loads((OUT126 / "data_check.json").read_text())
    body = (
        "| Fit periods | Median stocks scored | Fewest | Periods with fewer than 40 | Allowed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['fit_periods']} | {dc['stocks_median']:.0f} | {dc['stocks_min']} | {dc['periods_below_4n']} | 5 |\n\n"
        "Data check on the fit periods (expiries July 2016 to December 2020). The score needs 250 trading days of "
        "returns and round 10's files start in May 2016, so the first periods have no scores. More than 10% of fit "
        f"periods were short, so nothing was fitted or tested; the bar would have been p below {ALPHA126:.6f}."
    )
    (OUT126 / "report.md").write_text(f"# Round 126 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round126 -->.*?<!-- end:round126 -->",
                             lambda _: f"<!-- begin:round126 -->\n{body}\n<!-- end:round126 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
