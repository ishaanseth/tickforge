"""Tables for round 227 (docs/round227_plan.md): python scripts/round3/r227report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r227 import ALPHA227, OUT227

if __name__ == "__main__":
    dc = json.loads((OUT227 / "data_check.json").read_text())
    body = (
        "| Fortnights, February 2012 to December 2020 | Pages listed by NSDL | Pages with all eight sectors | Share "
        "| Needed |\n"
        "|---:|---:|---:|---:|---:|\n"
        f"| {dc['expected']} | {dc['pages']} | {dc['parsed_all_sectors']} | {100 * dc['share']:.1f}% | 90% |\n\n"
        "NSDL lists no page for the fortnights from April to November 2014 and from April to September 2015, so "
        "the data check failed and nothing was fitted or tested; the bar would have been p below "
        f"{ALPHA227:.6f}."
    )
    (OUT227 / "report.md").write_text(f"# Round 227 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round227 -->.*?<!-- end:round227 -->",
                             lambda _: f"<!-- begin:round227 -->\n{body}\n<!-- end:round227 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
