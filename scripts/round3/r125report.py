"""Tables for round 125 (docs/round125_plan.md): python scripts/round3/r125report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r125 import ALPHA125, OUT125


def body() -> str:
    fit = json.loads((OUT125 / "fit.json").read_text())["grid"]
    gross = {(g["n"], g["b"]): g for g in json.loads((OUT125 / "gross.json").read_text())}
    rows = ["| Idea | Setting | Beyond the market's carry a year | Before costs | Newey-West t | Years up | "
            "Names replaced a month | Qualifies? |", "|---|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for r in fit:
        g = gross[(r["n"], r["b"])]
        keep = "top N" if r["b"] == 1 else "kept while in the top 2N"
        rows.append(f"| 215. Dearest futures, shares kept | N = {r['n']}, {keep} | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return_before_costs'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                    f"{r['names_changed']:.0%} | {'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit periods only (rolls before the expiries of July 2016 to December 2020), net "
            "of costs, minus the same trade before costs on every eligible name. A setting qualifies with a "
            "Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Nothing "
            f"qualified, so nothing was tested; the bar would have been p below {ALPHA125:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT125 / "report.md").write_text(f"# Round 125 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round125 -->\n{b}\n<!-- end:round125 -->"
    readme.write_text(re.sub(r"<!-- begin:round125 -->.*?<!-- end:round125 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
