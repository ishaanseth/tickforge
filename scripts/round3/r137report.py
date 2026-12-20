"""Tables for round 137 (docs/round137_plan.md): python scripts/round3/r137report.py"""

from __future__ import annotations

import collections
import json
import re

from r3common import ROOT
from r137 import ALPHA137, OUT137

if __name__ == "__main__":
    dc = json.loads((OUT137 / "data_check.json").read_text())
    by_year = collections.Counter(str(d)[:4] for d, _ in dc["entries"])
    rows = ["| Window | Median entrants held | Fit periods with 3 or more | Enough? |", "|---:|---:|---:|:---:|"]
    for w in (90, 180):
        v = dc[f"W{w}"]
        rows.append(f"| {w} days | {v['median_names']:.0f} | {v['share_with_3']:.0%} | {'yes' if v['ok'] else 'no'} |")
    years = ", ".join(f"{y}: {n}" for y, n in sorted(by_year.items()))
    body = ("\n".join(rows) + f"\n\nEntries found, by year: {years}. Data check on the 54 fit periods (expiries July "
            "2016 to December 2020). NSE adds shares to the F&O segment in a few batches a year, so most periods had "
            f"fewer than 3 recent entrants and nothing was fitted or tested; the bar would have been p below "
            f"{ALPHA137:.6f}.")  # fmt: skip
    (OUT137 / "report.md").write_text(f"# Round 137 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round137 -->.*?<!-- end:round137 -->",
                             lambda _: f"<!-- begin:round137 -->\n{body}\n<!-- end:round137 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
