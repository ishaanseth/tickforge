"""Tables for round 208 (docs/round208_plan.md): python scripts/round3/r208report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r208 import ALPHA208, OUT208

if __name__ == "__main__":
    dc = json.loads((OUT208 / "data_check.json").read_text())
    lo, hi = dc["rho_10_90"]
    body = (
        "| Fit days with a reading | Needed | Median implied correlation | 10th to 90th percentile |\n"
        "|---:|---:|---:|---:|\n"
        f"| {100 * dc['share_with_reading']:.1f}% | 90% | {dc['median_rho']:.2f} | {lo:.2f} to {hi:.2f} |\n\n"
        "Data check on the fit days (January 2017 to December 2020). 95 of the 99 days without a reading are days on "
        "round 77's Nifty calendar with no F&O file in `data/nsefo/`, so the share fell just short of 90% and "
        f"nothing was fitted or tested; the bar would have been p below {ALPHA208:.6f}."
    )
    (OUT208 / "report.md").write_text(f"# Round 208 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round208 -->.*?<!-- end:round208 -->",
                             lambda _: f"<!-- begin:round208 -->\n{body}\n<!-- end:round208 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
