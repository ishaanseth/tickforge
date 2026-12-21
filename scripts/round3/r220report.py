"""Tables for round 220 (docs/round220_plan.md): python scripts/round3/r220report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r220 import ALPHA220, OUT220

if __name__ == "__main__":
    dc = json.loads((OUT220 / "data_check.json").read_text())
    v = dc["long1.0"]
    body = (
        "| Fit months | Months with all four prices | Needed |\n"
        "|---:|---:|---:|\n"
        f"| {v['fit_months']} | {100 * v['priced_share']:.1f}% | 90% |\n\n"
        "Data check on monthly expiries from January 2009 to December 2020 (the same for both settings). In 42 of "
        "the 44 months without all four prices, the following month's call or put at the near straddle's strike did "
        "not trade on the entry day, so nothing was fitted or tested; the bar would have been p below "
        f"{ALPHA220:.6f}."
    )
    (OUT220 / "report.md").write_text(f"# Round 220 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round220 -->.*?<!-- end:round220 -->",
                             lambda _: f"<!-- begin:round220 -->\n{body}\n<!-- end:round220 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
